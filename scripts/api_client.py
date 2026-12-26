"""Клієнт публічного API Prozorro.Продажі. Не записує дані до БД."""

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from email.utils import parsedate_to_datetime
import time

import requests

BASE_URL = "https://procedure.prozorro.sale/api/search/byDateModified"
RETRY_CODES = {408, 429, 500, 502, 503, 504}


@dataclass(frozen=True)
class Page:
    cursor: str
    next_cursor: str
    records: list[dict]


def _time(value):
    if not isinstance(value, str):
        raise ValueError("Очікується дата або час у форматі ISO 8601")
    if len(value) == 10:
        value += "T00:00:00Z"
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError("Для мітки часу потрібен часовий пояс")
    return dt.astimezone(timezone.utc)


def _retry_after(value):
    if not value:
        return 0
    try:
        return max(0, int(value))
    except ValueError:
        try:
            return max(0, parsedate_to_datetime(value).timestamp() - time.time())
        except (TypeError, ValueError, OverflowError):
            return 0


def _fetch(session, cursor, limit, attempts, delay):
    for attempt in range(attempts):
        wait = max(delay, 2 ** (attempt + 1))
        try:
            with session.get(
                f"{BASE_URL}/{cursor}",
                params={"limit": limit},
                timeout=(10, 60),
                allow_redirects=False,
            ) as response:
                if response.status_code == 200:
                    return response.json(parse_float=Decimal)
                if response.status_code not in RETRY_CODES or attempt + 1 == attempts:
                    response.raise_for_status()
                    raise RuntimeError(f"Неочікуваний HTTP {response.status_code}")
                wait = max(wait, _retry_after(response.headers.get("Retry-After")))
        except requests.exceptions.SSLError:
            raise
        except (
            requests.Timeout,
            requests.ConnectionError,
            requests.exceptions.ChunkedEncodingError,
        ):
            if attempt + 1 == attempts:
                raise
        time.sleep(wait)


def iter_pages(start, *, max_pages, limit=100, delay=2, attempts=3):
    """Повертає сторінки з включною межею. Повтори між сторінками допустимі.

    Зберігайте next_cursor лише разом з успішно обробленими записами.
    Неповна сторінка завершує поточний прохід. Відсутність прогресу
    на повній сторінці потребує перевірки, не пересувайте межу вручну.
    """
    if not 1 <= limit <= 100 or max_pages < 1 or attempts < 1 or delay < 0:
        raise ValueError("Перевірте limit, max_pages, attempts та delay")
    lower = _time(start)
    cursor = start if len(start) == 10 else lower.isoformat().replace("+00:00", "Z")
    with requests.Session() as session:
        for number in range(max_pages):
            if number:
                time.sleep(delay)
            rows = _fetch(session, cursor, limit, attempts, delay)
            if not isinstance(rows, list) or len(rows) > limit:
                raise ValueError("Неочікувана структура відповіді API")
            if not rows:
                return
            timestamps = []
            for row in rows:
                if (
                    not isinstance(row, dict)
                    or not row.get("_id")
                    or not row.get("auctionId")
                ):
                    raise ValueError("Процедура без ідентифікатора")
                timestamps.append(_time(row.get("dateModified")))
            if timestamps[0] < lower or timestamps != sorted(timestamps):
                raise ValueError("Порушено межу або порядок dateModified")
            upper = timestamps[-1]
            if upper == lower and len(rows) == limit:
                raise RuntimeError(
                    f"Курсор не просувається: {cursor}. Зупинка без пропуску межі."
                )
            next_cursor = upper.isoformat(timespec="microseconds").replace(
                "+00:00", "Z"
            )
            yield Page(cursor, next_cursor, rows)
            if len(rows) < limit:
                return
            lower, cursor = upper, next_cursor
