"""Запуск із кореня проєкту через python -m it_monitor.main."""

from contextlib import closing
from pathlib import Path
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
import os, sqlite3, sys, json, argparse
from .selection import classify, RULES
from .report import write_book, teal, blue, gold

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "database" / "auctions.db"
REPORTS = ROOT / "reports"
STATE = REPORTS / "monitor_state.json"
HISTORY = "prozorro_history_2025_2026"
SOURCE = "weekly_monitor_v1"
try:
    KYIV = ZoneInfo("Europe/Kyiv")
except KeyError:
    import pytz

    KYIV = pytz.timezone("Europe/Kiev")


def utc(s):
    if not s:
        return None
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        raise ValueError(f"Дата без часового поясу {s}")
    return dt.astimezone(timezone.utc)


def local(s):
    return utc(s).astimezone(KYIV).replace(tzinfo=None) if s else None


def cursor(c, source):
    row = c.execute(
        "select last_cursor from sync_state where source=?", (source,)
    ).fetchone()
    return row[0] if row else None


def make_report(c, now, preview, state):
    history = cursor(c, HISTORY)
    if not history:
        raise RuntimeError("Не знайдено курсор річного завантаження")
    end = cursor(c, SOURCE) or history
    if state and utc(end) < utc(state["cursor"]):
        raise RuntimeError("Курсор БД старіший за звіт. Перевірте відновлення бази.")
    anchor = (
        utc(state["cursor"])
        if state
        else utc(history) - timedelta(days=int(RULES["днів_першого_огляду"]))
    )
    known = state.get("shown", {})
    shown = dict(known)
    opened, other, deferred = [], [], []
    pending = {}
    for d in c.execute(
        "select auction_id, modified, reason from sync_deferred_items order by modified"
    ):
        pending[d["auction_id"]] = d
    for aid, d in list(pending.items()):
        good = c.execute(
            "select date_modified from auctions where auction_id=?", (aid,)
        ).fetchone()
        if good and utc(good[0]) >= utc(d["modified"]):
            del pending[aid]
            continue
        deferred.append(
            ["Перевірка", "Відкладено", None, None, d["reason"], None, None, aid]
            + [None] * 14
            + [local(d["modified"]), None]
        )
    sql = """select a.*, p.starting_price prev_price, p.currency prev_currency,
          p.vat_included prev_vat
          from auctions a left join auctions p on p.auction_id=a.previous_auction_id"""
    # Дата з запасом на різні формати часових міток. Точне порівняння в Python.
    args = ()
    if not preview:
        sql += """ where a.date_modified>=? or (a.status like 'active_%' and
                (a.tender_deadline>=? or a.tender_deadline is null))"""
        args = (
            (anchor - timedelta(days=1)).date().isoformat(),
            (now - timedelta(days=1)).date().isoformat(),
        )
    checked = 0
    for a in c.execute(sql, args):
        aid = a["auction_id"]
        if aid in pending:
            continue
        modified = utc(a["date_modified"])
        deadline = utc(a["tender_deadline"])
        active = a["status"] in (
            "active_tendering",
            "active_rectification",
            "active_enquiries",
            "active_auction",
        )
        live = active and deadline and deadline > now
        if not preview and not live and modified < anchor:
            continue
        items = c.execute(
            "select * from items where auction_ref=?", (a["id"],)
        ).fetchall()
        checked += 1
        if checked % 20000 == 0:
            print("Перевірено процедур", checked, flush=True)
        match = classify(a, items)
        if not match:
            continue
        priority, why = match
        last = known.get(aid)
        if not preview and not live and last == a["date_modified"]:
            continue
        repeat = bool(a["previous_auction_id"]) or (a["tender_attempts"] or 0) > 1
        event = (
            "Повторні"
            if repeat
            else "Перші" if a["tender_attempts"] == 1 else "Без даних"
        )
        if not preview:
            event = (
                (
                    "Без змін"
                    if last == a["date_modified"]
                    else "Зміни" if last else "Вперше"
                )
                + " • "
                + event
            )
        shown[aid] = a["date_modified"]
        price = a["starting_price"]
        old = a["prev_price"] if a["currency"] == a["prev_currency"] == "UAH" else None
        diff = (
            price / old - 1
            if old
            and price is not None
            and a["vat_included"] is not None
            and a["vat_included"] == a["prev_vat"]
            else None
        )
        unit = items[0] if len(items) == 1 else {}
        regions = ", ".join(sorted({i["region"] for i in items if i["region"]}))
        hours = int((deadline - now).total_seconds() // 3600) if live else None
        detail = " ".join((a["description"] or "").split())[:550]
        row = [
            event,
            priority,
            local(a["tender_deadline"]),
            hours,
            a["title"],
            price / 100 if price is not None and a["currency"] == "UAH" else None,
            diff,
            aid,
            None,
            None,
            a["organizer"],
            regions,
            a["tender_attempts"],
            a["status"],
            why,
            unit["quantity"] if unit else None,
            unit["unit_name"] if unit else None,
            {1: "Так", 0: "Ні"}.get(a["vat_included"]),
            a["lot_id"],
            a["previous_auction_id"],
            old / 100 if old is not None else None,
            local(a["date_published"]),
            local(a["date_modified"]),
            detail,
        ]
        (opened if live else other).append(row)
    opened.sort(key=lambda r: (r[0].startswith("Без змін"), r[1] != "Пріоритет", r[2]))
    other.sort(key=lambda r: r[22], reverse=True)
    mode = "ОГЛЯД БАЗИ • без оновлення" if preview else "МОНІТОРИНГ"
    stamp = now.astimezone(KYIV).strftime("%d.%m.%Y %H:%M")
    scope = "Курсор " + end[:19] + " UTC    •    Перевірено " + str(checked)
    tabs = [
        (
            "Відкриті",
            opened,
            teal,
            "Запас у календарних годинах на момент звіту. Перевірте прийом заявок на сайті. Жовті поля для власних нотаток.",
        ),
        (
            "Архів" if preview else "Інші зміни",
            other,
            blue,
            "Поза відкритим прийомом або строк невідомий. Зміна ціни за прямим посиланням на попередні торги. Перевірте склад.",
        ),
        (
            "Відкладено",
            deferred,
            gold,
            "Без фільтра за категорією. Останню версію не імпортовано. Перегляньте причину та відкрийте картку процедури.",
        ),
    ]
    if preview:
        tabs[0], tabs[1] = tabs[1], tabs[0]
    REPORTS.mkdir(exist_ok=True)
    file = REPORTS / (
        ("Preview_" if preview else "Monitor_") + now.strftime("%Y%m%d_%H%M%S_%fZ.xlsx")
    )
    tmp = file.with_suffix(".tmp.xlsx")
    write_book(tmp, tabs, stamp, mode, scope)
    tmp.replace(file)
    if not preview:
        temp = STATE.with_suffix(".tmp")
        temp.write_text(
            json.dumps(
                dict(cursor=end, shown=shown, report=file.name), ensure_ascii=False
            ),
            encoding="utf8",
        )
        temp.replace(STATE)
    print(
        "Перевірено:",
        checked,
        "Відкриті:",
        len(opened),
        "Інші:",
        len(other),
        "Відкладено:",
        len(deferred),
    )
    print("Звіт:", file)
    return file


def run(preview):
    state = (
        {}
        if preview or not STATE.exists()
        else json.loads(STATE.read_text(encoding="utf8"))
    )
    with closing(
        sqlite3.connect(
            DB.as_uri() + "?mode=" + ("ro" if preview else "rw"), uri=True, timeout=30
        )
    ) as c:
        c.row_factory = sqlite3.Row
        c.execute("pragma foreign_keys=on")
        if not preview:
            from .engine import run_sync

            start = cursor(c, SOURCE) or cursor(c, HISTORY)
            if not start:
                raise RuntimeError("Немає початкового курсора")
            if state and utc(start) < utc(state["cursor"]):
                raise RuntimeError("Звірте курсор та базу")
            print("Оновлення з", start, flush=True)
            from .backups import maintain

            maintain(c, ROOT / "backups", first=not cursor(c, SOURCE))
            result = run_sync(c, source=SOURCE, start=start, max_pages=500)
            print(result)
            if result["stop_reason"] != "pages_exhausted":
                raise RuntimeError(
                    "Досягнуто ліміту сторінок. Запустіть повторно для продовження."
                )
        c.execute("begin")
        return make_report(c, datetime.now(timezone.utc), preview, state)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["preview", "live"], required=True)
    args = p.parse_args()
    if not DB.is_file():
        raise FileNotFoundError(DB)
    REPORTS.mkdir(exist_ok=True)
    with (REPORTS / "monitor.lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt

            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        file = run(args.mode == "preview")
    if os.name == "nt":
        try:
            os.startfile(file)
        except OSError:
            print("Відкрийте звіт вручну у папці reports.")
