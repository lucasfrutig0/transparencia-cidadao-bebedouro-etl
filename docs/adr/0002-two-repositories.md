# Dois repositórios, com a API dentro do repo Web

O PRD sugeria um monorepo simples com `etl/` e `web/` no mesmo repositório. Decidimos manter dois repositórios: `transparencia-cidadao-bebedouro-etl` contém somente o ETL, e `transparencia-cidadao-bebedouro-web` contém o site e a API juntos, com as Pages Functions em `functions/api/`.

A razão é manter o repositório de ETL com responsabilidade única e evitar três repositórios para três componentes pequenos. Manter a API junto do Frontend evita um deploy separado, CORS e um segundo domínio: a separação entre Backend e Frontend continua lógica, dentro do mesmo projeto.

## Considered Options

- **Monorepo único com `etl/`, `api/` e `web/`**: era a sugestão do PRD, mas contraria a decisão de que este repositório é específico de ETL.
- **Três repositórios separados**: daria independência total de deploy, ao custo de um terceiro repositório e de CORS entre API e Web.
- **API em Worker separado, fora do projeto Web**: mais isolamento, porém dois projetos na Cloudflare para um MVP que não precisa disso.
