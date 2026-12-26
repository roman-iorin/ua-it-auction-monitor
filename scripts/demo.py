"""Синтетичні сторінки для локальної перевірки / Offline API fixtures."""

from pathlib import Path
import sqlite3
from .api_client import Page
from .database import initialize_sync_tables
from it_monitor.engine import run_sync

ROOT = Path(__file__).resolve().parents[1]
START = "2026-01-01"


def procedure(number, title, code, amount):
    return dict(
        _id=str(number),
        auctionId=f"DEMO-{number}",
        title={"uk_UA": title},
        dateModified=f"2026-01-0{number}T11:00:00Z",
        datePublished=f"2026-01-0{number}T10:00:00Z",
        tenderPeriod={"endDate": f"2026-01-{number+10}T18:00:00Z"},
        status="unsuccessful",
        tenderAttempts=1,
        sellingMethod="basicSell-english",
        value=dict(amount=amount, currency="UAH", valueAddedTaxIncluded=True),
        items=[
            dict(
                id="1",
                classification=dict(scheme="CAV", id=code),
                quantity=1,
                description={"uk_UA": title},
            )
        ],
    )


def pages():
    a = procedure(1, "Ноутбук ThinkPad", "30000000-9", "12500.35")
    b = procedure(2, "Термопринтер", "30174000-9", "2400")
    c = procedure(3, "Ноутбук ThinkPad", "30000000-9", "10000.28")
    c.update(previousAuctionId=a["auctionId"], tenderAttempts=2)
    c["items"].append(dict(id="2", description={"uk_UA": "Блок живлення"}, quantity=1))
    return [
        Page(START, b["dateModified"], [a, b]),
        Page(b["dateModified"], c["dateModified"], [b, c]),
    ]


def database():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.executescript((ROOT / "sql/00_schema.sql").read_text(encoding="utf8"))
    initialize_sync_tables(c)
    return c


def replay(c, source="demo", batch=None):
    return run_sync(
        c,
        source=source,
        start=START,
        max_pages=10,
        pages=pages() if batch is None else batch,
    )
