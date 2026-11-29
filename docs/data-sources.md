# Fontes de dados (validado em 28–29/11/2026)

Este registro contém o que foi confirmado ao vivo ou na documentação oficial das fontes. Substitui os marcadores de posição do PRD.

## TCESP — arquivos por município (CSV)

- `GET https://transparencia.tce.sp.gov.br/sites/default/files/csv/despesas-{municipio}-{ano}.zip`
- `GET https://transparencia.tce.sp.gov.br/sites/default/files/csv/receitas-{municipio}-{ano}.zip`
- Validado para `bebedouro/2025` e `bebedouro/2026`. O arquivo de despesas de 2026 tem 2,68 MB e `Last-Modified` em 25/11/2026; o de 2025 tem 3,39 MB e `Last-Modified` em 06/03/2026. A página do município declara atualização semanal.
- Cada ZIP contém um único CSV com delimitador `;`, terminações CRLF e codificação Windows-1252 (não UTF-8).

Cabeçalho de despesas (confirmado): `id_despesa_detalhe`, `ano_exercicio`, `ds_municipio`, `ds_orgao`, `mes_referencia`, `mes_ref_extenso`, `tp_despesa`, `nr_empenho`, `identificador_despesa`, `ds_despesa`, `dt_emissao_despesa`, `vl_despesa`, `ds_funcao_governo`, `ds_subfuncao_governo`, `cd_programa`, `ds_programa`, `cd_acao`, `ds_acao`, `ds_fonte_recurso`, `ds_cd_aplicacao_fixo`, `ds_modalidade_lic`, `ds_elemento`, `historico_despesa`.

- `ds_funcao_governo` contém os valores de **Categoria** esperados pelo PRD: ADMINISTRAÇÃO, AGRICULTURA, ASSISTÊNCIA SOCIAL, CULTURA, EDUCAÇÃO, SAÚDE, SANEAMENTO, URBANISMO etc. (confirmado nos 18 valores distintos do arquivo de 2025).
- `historico_despesa` é o campo de histórico ausente na API.
- `id_despesa_detalhe` identifica cada linha de forma estável.
- `tp_despesa` assume os mesmos valores da API: `Empenhado`, `Valor Liquidado`, `Valor Pago`, `Reforço`, `Anulação`.
- `vl_despesa` é string com formatação brasileira e pode ser negativa.

Cabeçalho de receitas (confirmado): `id_rec_arrec_detalhe`, `ano_exercicio`, `ds_municipio`, `ds_orgao`, `mes_referencia`, `mes_ref_extenso`, `ds_poder`, `ds_fonte_recurso`, `ds_cd_aplicacao_fixo`, `ds_cd_aplicacao_variavel`, `ds_categoria`, `ds_subcategoria`, `ds_fonte`, `ds_d1`, `ds_dd2`, `ds_d3`, `ds_tipo`, `vl_arrecadacao`.

## TCESP — Despesas (API JSON)

- `GET https://transparencia.tce.sp.gov.br/api/json/despesas/{municipio}/{exercicio}/{mes}`
- Consulta validada: `despesas/bebedouro/2025/1` respondeu com um array JSON, sem autenticação.
- `municipio` é o slug sem acentos (`bebedouro`); `exercicio` é o ano; `mes` vai de 1 a 12.
- A documentação oficial cita 2014–2019, mas há dados para 2025. A API é anônima e não documenta limites de requisição.

Campos confirmados na resposta: `orgao`, `mes`, `evento`, `nr_empenho`, `id_fornecedor`, `nm_fornecedor`, `dt_emissao_despesa`, `vl_despesa`.

- `evento` assume os valores `Empenhado`, `Valor Liquidado`, `Valor Pago`, `Reforço` e `Anulação`. O PRD escreve "Liquidado" e "Pago", mas as grafias reais são `Valor Liquidado` e `Valor Pago`.
- `vl_despesa` é uma string com formatação brasileira (ex.: `"8701,46"`, `"1.557.303,38"`) e pode ser negativa. Conversão direta para ponto flutuante não funciona.
- `mes` vem por extenso (ex.: `"Janeiro"`).
- `id_fornecedor` é uma string composta (ex.: `"CNPJ - PESSOA JURÍDICA - 45709920000111"`). Para pessoa física o CPF aparece parcialmente mascarado (ex.: `"PESSOA FÍSICA - 444678"`), então não é uma chave estável de **Fornecedor**.

Campos listados no PRD que **não existem** nesta API: `funcao`, `subfuncao`, `elemento_despesa`, `historico`.

## TCESP — Receitas (API JSON)

- `GET https://transparencia.tce.sp.gov.br/api/json/receitas/{municipio}/{exercicio}/{mes}`
- Consulta validada: `receitas/bebedouro/2025/1` respondeu com um array JSON, sem autenticação.
- Campos confirmados: `orgao`, `mes`, `ds_fonte_recurso`, `ds_cd_aplicacao_fixo`, `ds_alinea`, `ds_subalinea`, `vl_arrecadacao`.
- `vl_arrecadacao` também é string com formatação brasileira e pode ser negativa. A regra de somar apenas arrecadação líquida permanece aplicável ao campo `vl_arrecadacao`.

## Portal da Transparência Federal — Emendas parlamentares

- `GET https://api.portaldatransparencia.gov.br/api-de-dados/emendas`
- Parâmetros oficiais (Swagger): `codigoEmenda`, `numeroEmenda`, `nomeAutor`, `tipoEmenda`, `ano`, `codigoFuncao`, `codigoSubfuncao`, `pagina`. **Não existe parâmetro de município.**
- Autenticação obrigatória: header `chave-api-dados`, com token gratuito obtido em `portaldatransparencia.gov.br/api-de-dados/cadastrar-email`. O cadastro exige login gov.br (nível Prata/Ouro ou CPF com verificação em duas etapas) e o token é entregue no e-mail da conta gov.br. Validado ao vivo em 29/11/2026: HTTP 200 com o header correto.
- Campos confirmados na resposta: `codigoEmenda`, `ano`, `tipoEmenda`, `autor`, `nomeAutor`, `numeroEmenda`, `localidadeDoGasto`, `funcao`, `subfuncao`, `valorEmpenhado`, `valorLiquidado`, `valorPago`, `valorRestoInscrito`, `valorRestoCancelado`, `valorRestoPago`. Não há partido, UF do parlamentar nem status do repasse. `funcao` e `subfuncao` vêm como nomes, não códigos.
- Os valores monetários são strings com formatação brasileira (ex.: `"8.000,00"`). A paginação é de 15 registros por página; 2025 teve 421 páginas com dados (6.310 registros).
- Varredura das três anos do MVP (2024, 2025 e 2026) encontrou **zero** registros com `BEBEDOURO` em qualquer campo. Como não há filtro por município, a API não fornece emendas destinadas a Bebedouro.
- Alternativa parcial: `GET /api-de-dados/despesas/transferencias?mesAno=AAAAMM&codigoIbge=3506102&pagina=N` filtra por município, mas só oferece os tipos `Constitucionais e Royalties` e `Legais, Voluntárias e Específicas` — não identifica emendas parlamentares nem seus autores.
- A documentação oficial informa 400 requisições/minuto das 06:00 às 23:59 e 700 das 00:00 às 05:59. Fontes terceiras informam limites menores (90/300); a implementação deve usar retry com backoff e tratar HTTP 429.
- Lacunas em relação ao PRD: a API não fornece partido/UF do parlamentar nem um campo explícito de "status do repasse". O valor "destinado" também não aparece como campo próprio — há valores empenhado, liquidado e pago.

## BrasilAPI — enriquecimento de Fornecedor

- `GET https://brasilapi.com.br/api/cnpj/v1/{cnpj}`
- Consulta validada com o CNPJ `45709920000111`, sem autenticação.
- Campos confirmados e úteis ao produto: `razao_social`, `cnae_fiscal_descricao`, `data_inicio_atividade`, `municipio`, `uf`, `codigo_municipio_ibge`.
- `data_inicio_atividade` viabiliza o alerta de empresa recente; `cnae_fiscal_descricao` cobre o ramo de atividade; `municipio`/`uf` cobrem a sede. O CNPJ consultado também traz `codigo_municipio_ibge` igual a `3506102`, o que permite conferir se a empresa é do próprio município.

## Decisões sobre as lacunas

1. **Fonte primária**: os CSVs por município substituem a API JSON para despesas e receitas. A API permanece documentada como referência, mas não é usada no pipeline. A fonte publica **semanalmente**; o workflow **diário** reprocessa e publica apenas quando o conteúdo muda, então novos números aparecem no máximo uma vez por semana.
2. **Fornecedor pessoa física**: excluído dos rankings; somente registros com CNPJ entram no Top 20 e nos Top 5 por **Categoria**.
3. **Histórico no detalhe**: onde não houver `historico_despesa`, mostrar número do empenho, órgão, data de emissão, evento e valor.
4. **Emendas**: token cadastrado como secret do GitHub Actions e validado ao vivo. Como a API não filtra por município e não tem registros de Bebedouro, `amendments.json` será publicado como lista vazia e o Frontend mostrará que não há emendas disponíveis.
