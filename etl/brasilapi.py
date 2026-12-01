import httpx


def fetch_company(cnpj: str) -> dict:
    response = httpx.get(f"https://brasilapi.com.br/api/cnpj/v1/{cnpj}", timeout=30)
    response.raise_for_status()
    return response.json()
