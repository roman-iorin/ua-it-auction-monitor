"""Синхронізація процедури і повного переліку майна в одній транзакції."""

from .auction_store import upsert_auctions

_FIELDS = (
    "auction_ref",
    "item_id",
    "description",
    "classification_scheme",
    "classification_id",
    "classification_description",
    "quantity",
    "unit_code",
    "unit_name",
    "country",
    "region",
    "locality",
)
_UPDATE = ", ".join(f"{f} = excluded.{f}" for f in _FIELDS[2:])
_CHANGED = " or ".join(f"items.{f} is not excluded.{f}" for f in _FIELDS[2:])
_SQL = f"""
    insert into items ({', '.join(_FIELDS)})
    values ({', '.join(':' + f for f in _FIELDS)})
    on conflict(auction_ref, item_id) do update set
        {_UPDATE}, updated_at = current_timestamp
    where {_CHANGED}
"""


def sync_auction(conn, record, items=None, *, full_snapshot=False):
    """Зберегти підготовлену процедуру та її майно без зовнішнього commit.

    Викликати всередині begin immediate. Передавати повний список позицій,
    підготовлених через prepare_item, лише після перевірки сирого поля items.
    Не замінювати відсутнє поле порожнім списком. Якщо full_snapshot=True,
    явний порожній список видаляє всі позиції цієї процедури.
    """
    if not conn.in_transaction:
        raise RuntimeError("Спочатку виконайте begin immediate")
    conn.execute("savepoint sync_one_auction")
    try:
        counts = upsert_auctions(conn, [record])
        result = dict(counts, items_inserted=0, items_updated=0, items_deleted=0)
        if counts["inserted"] or counts["updated"]:
            if full_snapshot is not True or not isinstance(items, list):
                raise ValueError("Потрібен підтверджений повний список items")
            ref = record["id"]
            before = {
                r[0]
                for r in conn.execute(
                    "select item_id from items where auction_ref = ?", (ref,)
                )
            }
            incoming = set()
            for item in items:
                key = item["item_id"]
                if (
                    item["auction_ref"] != ref
                    or not isinstance(key, str)
                    or not key.strip()
                    or key in incoming
                ):
                    raise ValueError("Некоректна позиція або повторний item_id")
                incoming.add(key)
                if conn.execute(_SQL, item).rowcount:
                    name = "items_updated" if key in before else "items_inserted"
                    result[name] += 1

            removed = before - incoming
            conn.executemany(
                "delete from items where auction_ref = ? and item_id = ?",
                [(ref, key) for key in removed],
            )
            result["items_deleted"] = len(removed)
    except Exception:
        if conn.in_transaction:
            conn.execute("rollback to sync_one_auction")
            conn.execute("release sync_one_auction")
        raise
    conn.execute("release sync_one_auction")
    return result
