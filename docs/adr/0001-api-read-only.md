# API somente leitura, sem banco de dados

O PRD descreve um site puramente estático (SSG) em que o Frontend lê arquivos `.json` diretamente de `public/data/`. Decidimos introduzir uma API somente leitura, sem banco de dados, que serve os mesmos agregados gerados pelo ETL e expõe filtros e ordenação ao Frontend. A API roda como Pages Functions em TypeScript, no mesmo projeto do Frontend, e os JSONs continuam sendo commitados no repositório Web pelo GitHub Actions do ETL.

Escolhemos essa forma porque o Frontend passa a ter um contrato único e estável, sem pagar o custo de um banco ou de um runtime separado. Um backend com estado (usuários, alertas, histórico) foi descartado: o PRD não tem nenhum requisito que o exija, e ele pode ser adicionado depois sem alterar o contrato de leitura.

## Considered Options

- **JSONs estáticos lidos diretamente pelo Frontend**: mais simples, mas sem um ponto único para filtros, ordenação e evolução do contrato.
- **Backend com banco de dados**: permitiria estado e consultas irrestritas, mas introduz custo e complexidade sem requisito atual.
- **Transformação apenas em tempo de build**: manteria o SSG puro, mas não resolveria a separação entre Backend e Frontend pedida para o produto.
