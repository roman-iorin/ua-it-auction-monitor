"""Завантаження підготовлених процедур Prozorro.Продажі до SQLite."""

from datetime import datetime, timezone

# Імена полів визначені схемою, значення передаються параметрами.
FIELDS = (
    "id",
    "auction_id",
    "lot_id",
    "previous_auction_id",
    "title",
    "description",
    "organizer",
    "organizer_id",
    "organizer_id_scheme",
    "date_published",
    "date_modified",
    "auction_date",
    "tender_deadline",
    "date_completed",
    "starting_price",
    "currency",
    "vat_included",
    "guarantee",
    "registration_fee",
    "minimal_step",
    "status",
    "sale_type",
    "selling_method",
    "tender_attempts",
)

# Ідентифікатори та дата створення запису не змінюються.
_ASSIGNMENTS = ", ".join(f"{f} = excluded.{f}" for f in FIELDS[2:])
_UPSERT = f"""
    insert into auctions ({', '.join(FIELDS)})
    values ({', '.join(':' + f for f in FIELDS)})
    on conflict(id) do update set
        {_ASSIGNMENTS},
        updated_at = current_timestamp
"""


def _instant(value):
    """Порівнюємо моменти часу, а не рядки різних форматів."""
    moment = datetime.fromisoformat(value)
    if moment.tzinfo is None:
        raise ValueError(f"Часовий пояс не вказано: {value}")
    return moment.astimezone(timezone.utc)


def upsert_auctions(conn, records):
    """Обробити повні записи в активній транзакції без commit або rollback.

    Для кожного id оновлюємо лише новішу версію. Однакова дата зміни
    означає повторне отримання тієї самої версії. Лічильники за записами.
    Викликач має відкотити транзакцію в разі помилки.
    """
    if not conn.in_transaction:
        raise RuntimeError("Спочатку виконайте begin immediate")

    counts = {"inserted": 0, "updated": 0, "unchanged": 0, "older": 0}
    for record in records:
        if not record["id"] or not record["auction_id"]:
            raise ValueError("Відсутній ідентифікатор аукціону")
        incoming = _instant(record["date_modified"])
        old = conn.execute(
            "select auction_id, date_modified from auctions where id = ?",
            (record["id"],),
        ).fetchone()

        if old is None:
            action = "inserted"
        else:
            if old[0] != record["auction_id"]:
                raise ValueError(
                    f"Ідентифікатори процедури не збігаються: {record['id']}"
                )
            saved = _instant(old[1])
            if incoming <= saved:
                counts["unchanged" if incoming == saved else "older"] += 1
                continue
            action = "updated"

        conn.execute(_UPSERT, record)
        counts[action] += 1
    return counts
