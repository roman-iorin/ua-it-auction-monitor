"""Синхронізація Prozorro.Продажі. Одна сторінка — одна транзакція.

Використовуйте окреме ім'я source для кожного незалежного потоку.
Повторний запуск продовжує потік зі збереженої включної межі.
Не запускайте два завантаження того самого потоку одночасно.
"""

from itertools import islice
import json
from decimal import Decimal


def encode(value):
    if isinstance(value, Decimal):
        return {"__decimal__": str(value)}
    raise TypeError(type(value).__name__)


from scripts.api_client import iter_pages, _time
from scripts.database import get_sync_cursor, save_sync_cursor
from scripts.data_transform import prepare_auction, prepare_item
from scripts.item_store import sync_auction


def _finish(conn, run_id, status, message=None):
    with conn:
        conn.execute(
            """
            update sync_log set status = ?, finished_at = current_timestamp,
                error_message = ? where id = ?
        """,
            (status, message, run_id),
        )


def run_sync(conn, *, source, start, max_pages, pages=None, until=None):
    """Обробити обмежену кількість сторінок і повернути статистику.

    pages — готові сторінки для тестів без HTTP. Якщо pages=None, працює API.
    until — необов'язкова виключна верхня межа dateModified у UTC.
    success у журналі означає успіх запуску, а не повноту річної історії.
    У разі помилки журнал містить статистику лише підтверджених сторінок.
    """
    if conn.in_transaction or not conn.execute("pragma foreign_keys").fetchone()[0]:
        raise RuntimeError(
            "Потрібне вільне підключення з увімкненими зовнішніми ключами"
        )
    if not source or not isinstance(max_pages, int) or max_pages < 1:
        raise ValueError("Перевірте source та max_pages")
    with conn:
        conn.execute("""create table if not exists sync_deferred_items (
            source text not null, auction_id text not null, modified text not null,
            reason text not null, payload text not null,
            primary key(source, auction_id, modified))""")
    saved = get_sync_cursor(conn, source)
    cursor = saved or start
    stop = _time(until) if until else None
    if stop and _time(cursor) >= stop:
        raise ValueError("Збережений курсор уже досяг межі until")
    with conn:
        run_id = conn.execute(
            """
            insert into sync_log(source, start_cursor, end_cursor)
            values (?, ?, ?)
        """,
            (source, cursor, saved),
        ).lastrowid

    counts = dict(
        inserted=0,
        updated=0,
        unchanged=0,
        older=0,
        items_inserted=0,
        items_updated=0,
        items_deleted=0,
    )
    loaded = received = 0
    stop_reason = "pages_exhausted"
    try:
        if pages is None:
            pages = iter_pages(cursor, max_pages=max_pages)
        for page in islice(pages, max_pages):
            if _time(page.cursor) != _time(cursor):
                raise ValueError("Сторінка не відповідає поточному курсору")
            times = [_time(a["dateModified"]) for a in page.records]
            if (
                not times
                or times != sorted(times)
                or times[0] < _time(cursor)
                or times[-1] != _time(page.next_cursor)
            ):
                raise ValueError("Некоректна часова межа сторінки")
            reached = stop is not None and times[-1] >= stop
            rows = [a for a, t in zip(page.records, times) if stop is None or t < stop]
            if not rows:
                stop_reason = "until"
                break
            next_cursor = rows[-1]["dateModified"] if reached else page.next_cursor
            delta = dict.fromkeys(counts, 0)
            with conn:
                conn.execute("begin immediate")
                if get_sync_cursor(conn, source) != saved:
                    raise RuntimeError("Інший процес змінив курсор")
                valid = missing_items = 0
                for auction in rows:
                    # Не вважати відсутній або порожній список доказом видалення.
                    items = auction.get("items")
                    if not isinstance(items, list) or not items:
                        missing_items += 1
                        reason = (
                            "missing"
                            if "items" not in auction
                            else (
                                "null"
                                if items is None
                                else (
                                    "empty"
                                    if isinstance(items, list)
                                    else "invalid_type"
                                )
                            )
                        )
                    else:
                        try:
                            record = prepare_auction(auction)
                        except ValueError as exc:
                            if not str(exc).startswith("Непідтримувана валюта: "):
                                raise
                            reason = str(exc)
                        else:
                            reason = None
                    if reason is not None:
                        conn.execute(
                            """insert into sync_deferred_items
                            (source, auction_id, modified, reason, payload) values (?,?,?,?,?)
                            on conflict(source, auction_id, modified) do nothing""",
                            (
                                source,
                                auction["auctionId"],
                                auction["dateModified"],
                                reason,
                                json.dumps(auction, ensure_ascii=False, default=encode),
                            ),
                        )
                        continue
                    valid += 1
                    changes = sync_auction(
                        conn,
                        record,
                        [prepare_item(auction, item) for item in items],
                        full_snapshot=True,
                    )
                    for key in delta:
                        delta[key] += changes[key]
                if len(rows) >= 10 and missing_items * 2 > len(rows):
                    raise ValueError("Масова відсутність items. Сторінку відкочено")
                save_sync_cursor(conn, source, next_cursor)
                conn.execute(
                    """
                    update sync_log set pages_loaded = pages_loaded + 1,
                        records_received = records_received + ?,
                        records_inserted = records_inserted + ?,
                        records_updated = records_updated + ?,
                        end_cursor = ? where id = ?
                """,
                    (
                        len(rows),
                        delta["inserted"],
                        delta["updated"],
                        next_cursor,
                        run_id,
                    ),
                )
            saved = cursor = next_cursor
            loaded += 1
            received += len(rows)
            for key in counts:
                counts[key] += delta[key]
            if loaded == 1 or loaded % 50 == 0 or valid < len(rows):
                n = conn.execute(
                    "select count(*) from sync_deferred_items where source=?", (source,)
                ).fetchone()[0]
                print(
                    f"Сторінок: {loaded} | Курсор: {cursor} | Відкладено загалом: {n}",
                    flush=True,
                )
            if reached:
                stop_reason = "until"
                break
            if loaded == max_pages:
                stop_reason = "max_pages"
    except (Exception, KeyboardInterrupt) as exc:
        status = "interrupted" if isinstance(exc, KeyboardInterrupt) else "error"
        _finish(conn, run_id, status, f"{type(exc).__name__}: {exc}"[:500])
        raise
    _finish(conn, run_id, "success")
    return dict(
        run_id=run_id,
        pages_loaded=loaded,
        records_received=received,
        **counts,
        end_cursor=saved,
        stop_reason=stop_reason,
    )
