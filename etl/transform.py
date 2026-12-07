import re
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from .config import PAID_EVENT, normalize_event
from .source import YearData

ZERO = Decimal("0")
TOP_SUPPLIERS = 20


def parse_money(value: str | None) -> Decimal:
    if not value or not value.strip():
        return ZERO
    return Decimal(value.strip().replace(".", "").replace(",", "."))


def supplier_cnpj(identifier: str | None) -> str | None:
    if not identifier or "CNPJ" not in identifier:
        return None
    match = re.search(r"\d{14}", identifier)
    return match.group() if match else None


def iso_utc(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _paid_rows(data: YearData):
    for row in data.expenses:
        if normalize_event(row["tp_despesa"]) == PAID_EVENT:
            yield row


def _cnpj_rows(data: YearData, rows):
    for row in rows:
        cnpj = supplier_cnpj(row["identificador_despesa"])
        if cnpj is not None:
            yield cnpj, row


def _paid_supplier_rows(data: YearData):
    return _cnpj_rows(data, _paid_rows(data))


def _paid_totals(data: YearData) -> dict[str, Decimal]:
    totals: dict[str, Decimal] = defaultdict(lambda: ZERO)
    for cnpj, row in _paid_supplier_rows(data):
        totals[cnpj] += parse_money(row["vl_despesa"])
    return totals


def top_supplier_cnpjs(data: YearData) -> set[str]:
    totals = _paid_totals(data)
    ranked = sorted(totals.items(), key=lambda item: (-item[1], item[0]))
    return {cnpj for cnpj, _ in ranked[:TOP_SUPPLIERS]}


def _money_string(value: Decimal) -> str:
    return f"{value:.2f}"


def _percent(value: Decimal, total: Decimal) -> float | None:
    if total == ZERO:
        return None
    return float(round(value / total * 100, 2))


def _revenue(data: YearData) -> Decimal:
    return sum((parse_money(row["vl_arrecadacao"]) for row in data.revenue), ZERO)


def summary(data_by_year: dict[int, YearData], year: int, processed_at: datetime) -> dict:
    data = data_by_year[year]
    revenue = _revenue(data)
    paid = sum((parse_money(row["vl_despesa"]) for row in _paid_rows(data)), ZERO)

    previous_revenue = None
    change_percent = None
    if year - 1 in data_by_year:
        previous_revenue = _revenue(data_by_year[year - 1])
        change_percent = _percent(revenue - previous_revenue, previous_revenue)

    return {
        "year": year,
        "total_revenue": _money_string(revenue),
        "previous_year_revenue": (
            _money_string(previous_revenue) if previous_revenue is not None else None
        ),
        "revenue_change_percent": change_percent,
        "total_paid": _money_string(paid),
        "executed_percent": _percent(paid, revenue),
        "balance": _money_string(revenue - paid),
        "processed_at": iso_utc(processed_at),
        "source_last_modified": iso_utc(data.last_modified),
    }


def categories(data: YearData, year: int) -> dict:
    totals: dict[str, Decimal] = defaultdict(lambda: ZERO)
    suppliers: dict[str, dict[str, Decimal]] = defaultdict(lambda: defaultdict(lambda: ZERO))

    for cnpj, row in _paid_supplier_rows(data):
        category = row["ds_funcao_governo"]
        amount = parse_money(row["vl_despesa"])
        totals[category] += amount
        suppliers[category][cnpj] += amount

    ranked = sorted(totals.items(), key=lambda item: (-item[1], item[0]))
    nonzero = [(category, amount) for category, amount in ranked if amount != ZERO]
    total_paid = sum(totals.values(), ZERO)

    def category_entry(category: str, amount: Decimal) -> dict:
        top_suppliers = sorted(
            suppliers[category].items(), key=lambda item: (-item[1], item[0])
        )[:5]
        return {
            "category": category,
            "total_paid": _money_string(amount),
            "share_percent": _percent(amount, total_paid),
            "suppliers": [
                {"cnpj": cnpj, "total_paid": _money_string(value)}
                for cnpj, value in top_suppliers
            ],
        }

    return {
        "year": year,
        "largest": [category_entry(category, amount) for category, amount in nonzero[:5]],
        "smallest": [
            category_entry(category, amount) for category, amount in reversed(nonzero[-5:])
        ],
    }


def _expense_detail(row: dict[str, str]) -> dict:
    return {
        "history": row["historico_despesa"],
        "empenho_number": row["nr_empenho"],
        "agency": row["ds_orgao"],
        "issue_date": row["dt_emissao_despesa"],
        "event": normalize_event(row["tp_despesa"]),
        "value": _money_string(parse_money(row["vl_despesa"])),
    }


def _first_issue_date(expenses: list[dict]) -> date | None:
    dates = []
    for expense in expenses:
        try:
            dates.append(
                datetime.strptime(expense["issue_date"].strip(), "%d/%m/%Y").date()
            )
        except (ValueError, AttributeError):
            continue
    return min(dates) if dates else None


def _recent_company(company: dict, expenses: list[dict]) -> bool:
    value = company.get("opening_date", "")
    if not value:
        return False
    try:
        opening = date.fromisoformat(value[:10])
    except ValueError:
        return False
    first = _first_issue_date(expenses)
    if first is None:
        return False
    return timedelta(0) <= first - opening < timedelta(days=365)


def suppliers(data: YearData, year: int, companies: dict[str, dict]) -> dict:
    totals = _paid_totals(data)
    details: dict[str, list[dict]] = defaultdict(list)
    for cnpj, row in _cnpj_rows(data, data.expenses):
        details[cnpj].append(_expense_detail(row))

    ranked = sorted(totals.items(), key=lambda item: (-item[1], item[0]))[:TOP_SUPPLIERS]
    total_paid = sum(totals.values(), ZERO)

    def supplier_entry(position: int, cnpj: str, amount: Decimal) -> dict:
        company = companies.get(cnpj, {})
        return {
            "position": position,
            "cnpj": cnpj,
            "name": company.get("name", ""),
            "cnae": company.get("cnae", ""),
            "total_paid": _money_string(amount),
            "share_percent": _percent(amount, total_paid),
            "opening_date": company.get("opening_date", ""),
            "city": company.get("city", ""),
            "recent_company": _recent_company(company, details[cnpj]),
            "expenses": details[cnpj],
        }

    return {
        "year": year,
        "suppliers": [
            supplier_entry(position, cnpj, amount)
            for position, (cnpj, amount) in enumerate(ranked, start=1)
        ],
    }
