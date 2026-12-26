"""Функції трансформації даних Prozorro.Продажі."""

from decimal import Decimal


def money_to_integer(money):
    """Перетворює гривні у копійки."""

    if not money or money.get("amount") is None:
        return None

    currency = money.get("currency")

    if currency != "UAH":
        raise ValueError(f"Непідтримувана валюта: {currency}")

    amount = Decimal(str(money["amount"]))

    amount_minor = amount * 100

    if amount_minor != amount_minor.to_integral_value():
        raise ValueError(f"Надмірна точність суми: {amount}")

    return int(amount_minor)


def extract_organizer(auction):

    entity = auction.get("sellingEntity") or {}

    # Альтернативне джерело інформації

    if not (entity.get("name") or {}).get("uk_UA"):

        related = auction.get("relatedOrganizations") or {}

        entity = related.get("sellingEntity") or {}

    # Отримання назви організації

    name = (entity.get("name") or {}).get("uk_UA")

    # Отримання ідентифікатора

    identifier = entity.get("identifier") or {}

    scheme = identifier.get("scheme")

    # Збереження лише кодів ЄДРПОУ

    organizer_id = identifier.get("id") if scheme == "UA-EDR" else None

    return {
        "organizer": name,
        "organizer_id": organizer_id,
        "organizer_id_scheme": scheme,
    }


def prepare_auction(auction):

    # Інформація про організатора

    org = extract_organizer(auction)

    # Мінімізація персональних даних

    if org["organizer_id_scheme"] != "UA-EDR":
        org["organizer"] = None

    # Фінансові параметри

    value = auction.get("value") or {}

    # Часові параметри

    auction_period = auction.get("auctionPeriod") or {}
    tender_period = auction.get("tenderPeriod") or {}

    # Формування запису

    return {
        "id": auction["_id"],
        "auction_id": auction["auctionId"],
        "lot_id": auction.get("lotId"),
        "previous_auction_id": auction.get("previousAuctionId"),
        "title": (auction.get("title") or {}).get("uk_UA"),
        "description": (auction.get("description") or {}).get("uk_UA"),
        "organizer": org["organizer"],
        "organizer_id": org["organizer_id"],
        "organizer_id_scheme": org["organizer_id_scheme"],
        "date_published": auction.get("datePublished"),
        "date_modified": auction["dateModified"],
        "auction_date": auction_period.get("startDate"),
        "tender_deadline": tender_period.get("endDate"),
        "date_completed": auction.get("dateCompleted"),
        "starting_price": money_to_integer(value),
        "currency": value.get("currency"),
        "vat_included": value.get("valueAddedTaxIncluded"),
        "guarantee": money_to_integer(auction.get("guarantee")),
        "registration_fee": money_to_integer(auction.get("registrationFee")),
        "minimal_step": money_to_integer(auction.get("minimalStep")),
        "status": auction.get("status"),
        "sale_type": auction.get("saleType"),
        "selling_method": auction.get("sellingMethod"),
        "tender_attempts": auction.get("tenderAttempts"),
    }


def prepare_item(auction, item):

    # Класифікатор майна

    classification = item.get("classification") or {}

    # Одиниці вимірювання

    unit = item.get("unit") or {}

    # Географічне розташування

    address = item.get("address") or {}

    # Кількість майна

    quantity = item.get("quantity")

    # Формування запису

    return {
        "auction_ref": auction["_id"],
        "item_id": item["id"],
        "description": (item.get("description") or {}).get("uk_UA"),
        "classification_scheme": classification.get("scheme"),
        "classification_id": classification.get("id"),
        "classification_description": (classification.get("description") or {}).get(
            "uk_UA"
        ),
        "quantity": float(quantity) if quantity is not None else None,
        "unit_code": unit.get("code"),
        "unit_name": (unit.get("name") or {}).get("uk_UA"),
        "country": (address.get("countryName") or {}).get("uk_UA"),
        "region": (address.get("region") or {}).get("uk_UA"),
        "locality": (address.get("locality") or {}).get("uk_UA"),
    }
