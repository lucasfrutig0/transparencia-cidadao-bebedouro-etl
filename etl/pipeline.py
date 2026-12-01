import json
from datetime import datetime, timezone
from pathlib import Path

from .config import YEARS
from .source import Fetcher, http_fetch, load_year
from .transform import categories, summary


def _write(path: Path, data: dict) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def run(
    years: tuple[int, ...] = YEARS,
    fetcher: Fetcher = http_fetch,
    output_dir: Path = Path("output"),
    processed_at: datetime | None = None,
) -> None:
    if processed_at is None:
        processed_at = datetime.now(timezone.utc)
    output_dir.mkdir(parents=True, exist_ok=True)
    data_by_year = {year: load_year(year, fetcher) for year in years}
    for year in years:
        _write(output_dir / f"summary_{year}.json", summary(data_by_year, year, processed_at))
        _write(output_dir / f"categories_{year}.json", categories(data_by_year[year], year))
