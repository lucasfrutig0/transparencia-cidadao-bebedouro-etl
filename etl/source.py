import csv
import io
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import httpx

from .config import CSV_DELIMITER, CSV_ENCODING, CSV_URL, MUNICIPALITY

Fetcher = Callable[[str, int], tuple[bytes, datetime]]


@dataclass(frozen=True)
class YearData:
    expenses: list[dict[str, str]]
    revenue: list[dict[str, str]]
    last_modified: datetime


def http_fetch(kind: str, year: int) -> tuple[bytes, datetime]:
    url = CSV_URL.format(kind=kind, municipality=MUNICIPALITY, year=year)
    response = httpx.get(url, timeout=60)
    response.raise_for_status()
    modified = parsedate_to_datetime(response.headers["Last-Modified"])
    if modified.tzinfo is None:
        modified = modified.replace(tzinfo=timezone.utc)
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        return archive.read(archive.namelist()[0]), modified.astimezone(timezone.utc)


def load_year(year: int, fetcher: Fetcher) -> YearData:
    expense_bytes, expense_date = fetcher("despesas", year)
    revenue_bytes, revenue_date = fetcher("receitas", year)
    return YearData(
        _parse_csv(expense_bytes),
        _parse_csv(revenue_bytes),
        max(expense_date, revenue_date),
    )


def _parse_csv(data: bytes) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(data.decode(CSV_ENCODING)), delimiter=CSV_DELIMITER))
