import httpx

# Identify the client; BrasilAPI's bot protection may reject the default httpx User-Agent.
USER_AGENT = (
    "transparencia-cidadao-bebedouro-etl/1.0 "
    "(+https://github.com/lucasfrutig0/transparencia-cidadao-bebedouro-etl)"
)


def fetch_company(cnpj: str) -> dict:
    response = httpx.get(
        f"https://brasilapi.com.br/api/cnpj/v1/{cnpj}",
        headers={"User-Agent": USER_AGENT},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()
