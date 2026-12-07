# Arquitetura — Transparência Cidadão - Bebedouro

Visão geral do produto e dos limites entre ETL, Backend e Frontend. O vocabulário usado aqui está em [`GLOSSARY.md`](../GLOSSARY.md); as decisões que não são óbvias estão em [`docs/adr/`](./adr/); os endpoints validados das fontes estão em [`docs/data-sources.md`](./data-sources.md).

## Escopo

Monitoramento das finanças públicas de Bebedouro-SP (IBGE `3506102`) a partir do TCESP, do Portal da Transparência Federal e da BrasilAPI. O MVP cobre os anos de 2024 a 2026 e processa os dados semanalmente, na mesma cadência em que o TCESP atualiza os CSVs municipais.

## Componentes

| Componente | Repositório | Responsabilidade | Stack |
| ---------- | ----------- | ---------------- | ----- |
| ETL | [`transparencia-cidadao-bebedouro-etl`](https://github.com/lucasfrutig0/transparencia-cidadao-bebedouro-etl) (este) | Coletar, validar, agregar e publicar os dados | Python 3.11+, `httpx`, `pydantic` |
| Web + API | [`transparencia-cidadao-bebedouro-web`](https://github.com/lucasfrutig0/transparencia-cidadao-bebedouro-web) | Site e API somente leitura | Astro, React + TypeScript, Tailwind, Cloudflare Pages Functions |

O ETL é o único produtor dos dados. A API apenas lê os arquivos publicados e não escreve em nenhum lugar. O Frontend consome somente a API e não acessa as fontes externas diretamente.

## Fluxo de dados

1. Um GitHub Actions semanal executa o ETL no repositório de ETL, alinhado à cadência de publicação do TCESP.
2. O ETL baixa os CSVs por município do TCESP para despesas e receitas, valida os registros com `pydantic` e agrega os resultados por ano. O enriquecimento de **Fornecedor** usa a BrasilAPI; emendas resultam em lista vazia, conforme as fontes descritas em [`docs/data-sources.md`](./data-sources.md).
3. O workflow commita os JSONs gerados em `public/data/` no repositório Web somente quando o conteúdo mudou.
4. A atualização dos arquivos dispara o rebuild da Cloudflare Pages; as Pages Functions em `functions/api/` servem os mesmos arquivos ao Frontend.

Não há banco de dados. O estado dos dados é o próprio arquivo publicado, o que mantém o custo de hospedagem próximo de zero. Os CSVs do TCESP são atualizados **semanalmente** pelo órgão e o job segue a mesma cadência, publicando somente quando o conteúdo mudou. A data da fonte continua exposta para que o usuário saiba quando os números foram efetivamente publicados pelo TCESP.

## Contrato de dados

Os arquivos ficam em `public/data/` no repositório Web. Cada um é de propriedade exclusiva do ETL.

| Arquivo | Conteúdo |
| ------- | -------- |
| `summary_YYYY.json` | Total arrecadado, variação contra o mesmo período do ano anterior, total efetivamente pago, percentual executado, saldo do período, data/hora da última mudança dos números publicados e data da última modificação dos CSVs de origem. |
| `categories_YYYY.json` | Top 5 categorias com maior gasto e Top 5 com menor gasto, cada uma com valor pago, percentual do orçamento e seus 5 maiores fornecedores. |
| `suppliers_YYYY.json` | Top 20 fornecedores por valor pago, com posição, nome, ramo CNAE, total pago, share, alerta de empresa recente e detalhes dos empenhos reconstruídos dos campos disponíveis. |
| `amendments.json` | Lista vazia no MVP: a fonte oficial não fornece emendas filtradas por município nem partido/UF ou status do repasse. |

Regras do contrato:

- `Categoria` é o campo `ds_funcao_governo` do CSV de despesas do TCESP (Saúde, Educação, Urbanismo...). `ds_subfuncao_governo` não é usada como categoria no MVP.
- `Valor Pago` é a métrica principal de gasto. `Empenhado` aparece apenas no detalhe dos empenhos e nunca entra nas somas de saída de caixa.
- O enriquecimento de Fornecedor consulta apenas os CNPJs do Top 20 de cada ano; as categorias publicam só CNPJ e valor, sem nome ou CNAE.
- A API expõe seleção por ano, ordenação e paginação sobre esses arquivos; buscas fora dos agregados publicados exigem uma mudança de contrato.
- As duas datas do sumário são ISO-8601 em UTC. A data de processamento indica quando os números publicados mudaram pela última vez, não a última execução do ETL; a data da fonte indica quando o TCESP publicou os CSVs. O Frontend deve mostrar as duas, para não sugerir que os números mudam diariamente.
- `amendments.json` é publicado como lista vazia enquanto a fonte oficial não fornecer emendas filtradas por município.

### Campos dos JSONs gerados

- `summary_YYYY.json`: `year`, `total_revenue`, `previous_year_revenue` (`null` em 2024, sem ano anterior no recorte), `revenue_change_percent`, `total_paid`, `executed_percent`, `balance`, `processed_at` e `source_last_modified`.
- `categories_YYYY.json`: `year`, `largest` e `smallest` (até 5 categorias cada). Cada categoria traz `category`, `total_paid`, `share_percent` e `suppliers` (até 5, com `cnpj` e `total_paid`).
- `suppliers_YYYY.json`: `year` e `suppliers` (até 20). Cada item traz `position`, `cnpj`, `name`, `cnae`, `total_paid`, `share_percent`, `opening_date`, `city`, `recent_company` e `expenses` (com `history`, `empenho_number`, `agency`, `issue_date`, `event` e `value`).
- Valores monetários são strings decimais exatas (ex.: `"507554814.63"`), sem separador de milhar; percentuais são números e datas são ISO-8601 UTC com `Z`.
- Os totais do sumário incluem todo **Valor Pago**; os rankings incluem somente registros com CNPJ.
- O enriquecimento usa `cache/cnpjs.json` para não repetir consultas à BrasilAPI dentro da mesma execução; no GitHub Actions o cache não é persistido entre runs, e cada run consulta só o Top 20 de cada ano.

## Decisões relacionadas

- [ADR-0001 — API somente leitura, sem banco de dados](./adr/0001-api-read-only.md)
- [ADR-0002 — Dois repositórios, com a API dentro do repo Web](./adr/0002-two-repositories.md)
