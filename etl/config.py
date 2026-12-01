YEARS = (2024, 2025, 2026)
MUNICIPALITY = "bebedouro"
CSV_URL = (
    "https://transparencia.tce.sp.gov.br/sites/default/files/csv/"
    "{kind}-{municipality}-{year}.zip"
)
CSV_ENCODING = "cp1252"
CSV_DELIMITER = ";"
PAID_EVENT = "Valor Pago"
PAID_EVENT_ALIASES = {"Pago": PAID_EVENT}


def normalize_event(value: str) -> str:
    value = value.strip()
    return PAID_EVENT_ALIASES.get(value, value)
