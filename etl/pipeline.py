import json
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

from .brasilapi import fetch_company
from .config import YEARS
from .source import Fetcher, http_fetch, load_year
from .transform import categories, suppliers, summary, top_supplier_cnpjs

CompanyLookup = Callable[[str], dict]


def _write(path: Path, data: dict | list) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _load_cache(path: Path) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def _cache_company(data: dict) -> dict:
    return {
        "name": data.get("razao_social", ""),
        "cnae": data.get("cnae_fiscal_descricao", ""),
        "opening_date": data.get("data_inicio_atividade", ""),
        "city": data.get("municipio", ""),
    }


def run(
    years: tuple[int, ...] = YEARS,
    fetcher: Fetcher = http_fetch,
    output_dir: Path = Path("output"),
    processed_at: datetime | None = None,
    cnpj_lookup: CompanyLookup = fetch_company,
    cache_path: Path = Path("cache/cnpjs.json"),
) -> None:
    if processed_at is None:
        processed_at = datetime.now(timezone.utc)
    output_dir.mkdir(parents=True, exist_ok=True)
    data_by_year = {year: load_year(year, fetcher) for year in years}

    cache = _load_cache(cache_path)
    for cnpj in sorted({c for year in years for c in top_supplier_cnpjs(data_by_year[year])}):
        if cnpj not in cache:
            cache[cnpj] = _cache_company(cnpj_lookup(cnpj))
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    _write(cache_path, cache)

    for year in years:
        data = data_by_year[year]
        _write(output_dir / f"summary_{year}.json", summary(data_by_year, year, processed_at))
        _write(output_dir / f"categories_{year}.json", categories(data, year))
        _write(output_dir / f"suppliers_{year}.json", suppliers(data, year, cache))

    # The official API has no municipality filter and returned no Bebedouro amendments.
    _write(output_dir / "amendments.json", [])
