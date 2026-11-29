# PRD: Monitor Cidadão Bebedouro (MVP v1.0)

## 1. Visão Geral do Produto
* **Nome do Projeto:** Monitor Cidadão Bebedouro *(sugestão)*
* **Objetivo:** Traduzir dados contábeis públicos da Prefeitura de Bebedouro (SP) em uma interface visual, acessível e intuitiva para incentivar o controle social e o acompanhamento cidadão dos gastos públicos.
* **Público-Alvo:** Moradores de Bebedouro, jornalistas locais, membros de conselhos municipais e observatórios sociais.
* **Município Alvo (MVP):** Bebedouro - SP (Slug TCESP: `bebedouro` | Código IBGE: `3506102`).

---

## 2. Arquitetura Técnica & Stack

### 2.1. Pipeline de Dados (ETL) & Back-end
* **Linguagem:** Python 3.11+
* **Bibliotecas:** `httpx` ou `requests` (requisições assíncronas/paralelas), `pandas` ou `polars` (limpeza e agregação), `pydantic` (validação de esquema).
* **Estratégia de Execução:** **SSG / Pré-processamento Diário (Zero-Database Cost)**.
  * Como os dados fiscais não mudam a cada segundo, um workflow no **GitHub Actions** roda 1x ao dia (ex: às 04:00 AM), executa os scripts Python, processa os dados brutos das APIs e gera arquivos `.json` estáticos otimizados.
  * *Benefício:* Zero custo de servidor Python rodando 24/7, tempo de resposta de milissegundos na borda (CDN) e proteção contra instabilidades da API do TCESP.

  > **Nota de validação (29/11/2026):** o TCESP publica os CSVs municipais **semanalmente**. O agendamento diário continua válido para reprocessar os dados, mas novos números só aparecem quando o órgão atualiza a fonte. Os detalhes estão em `docs/data-sources.md`.

### 2.2. Front-end
* **Framework Principal:** **Astro** (modo estático ou híbrido com `@astrojs/cloudflare`).
* **Ilhas Interativas:** **React 18+ com TypeScript** (usado para gráficos, modais de detalhes e tabelas ordenáveis).
* **Estilização & UI:** **Tailwind CSS** + **ShadCN UI** (Cards, Badges, Dialogs, Tables, Tabs, Skeletons, Sheets, Progress).
* **Visualização de Dados:** `Recharts` ou `Tremor` (compatíveis com React e Tailwind).

### 2.3. Infraestrutura & Deploy
* **Hospedagem:** **Cloudflare Pages** (conectado ao repositório GitHub).
* **Gatilho de Atualização:** Sempre que o GitHub Actions atualiza os arquivos `.json` de dados no repositório (ou via Webhook de deploy da Cloudflare), o site é reconstruído automaticamente em segundos com os números do dia.

---

## 3. Fontes de Dados & Regras de Negócio (ETL)

1. **TCESP - Despesas:** `GET https://tce.sp.gov.br{ano}/{mes}`
   * *Campos extraídos:* `orgao`, `mes`, `evento` (Empenhado, Liquidado, Pago), `nr_empenho`, `id_fornecedor` (CNPJ/CPF), `nm_fornecedor`, `dt_emissao_despesa`, `vl_despesa`, `funcao`, `subfuncao`, `elemento_despesa`, `historico`.
   * *Regra Contábil:* Para evitar duplicidade de valores, o ETL deve separar claramente o que é **Empenhado** (reservado) do que é efetivamente **Pago** (`evento == "Valor Pago"`), usando o **Valor Pago** como métrica principal de saída de caixa.
2. **TCESP - Receitas:** `GET https://tce.sp.gov.br{ano}/{mes}`
   * *Regra Contábil:* Somar apenas registros de arrecadação líquida (`vl_arrecadacao`).
3. **Portal da Transparência Federal (Emendas):** `GET https://portaldatransparencia.gov.br` (Filtro: Município `3506102`).
4. **BrasilAPI (Enriquecimento de Fornecedores):** `GET https://brasilapi.com.br{cnpj}`
   * *Regra de Cache:* Consultar apenas CNPJs novos que ainda não estejam salvos num arquivo local `cache/cnpjs.json` para não estourar limite de requisições.

---

## 4. Requisitos Funcionais (Módulos do MVP)

### Módulo 1: Termômetro Financeiro de Bebedouro (Hero Section)
* **Objetivo:** Dar contexto macro em 5 segundos.
* **Componentes (ShadCN `Card`):**
  * **Card 1 - Total Arrecadado (Ano Atual):** Soma das receitas até o último mês disponível + badge comparativo (`+X%` ou `-X%` em relação ao mesmo período do ano anterior).
  * **Card 2 - Total Efetivamente Pago (Ano Atual):** Soma das despesas pagas + percentual executado em relação ao arrecadado.
  * **Card 3 - Saldo do Período:** Diferença visual simples entre o que entrou e o que saiu.
  * **Filtro Global:** Seletor de Ano (`2026`, `2025`, `2024`).

### Módulo 2: Raio-X das Categorias ("Onde gasta mais vs. Onde gasta menos")
* **Objetivo:** Comparação imediata das prioridades da gestão, agrupando pelo campo `funcao` ou `subfuncao` do TCESP (ex: *Saúde, Educação, Urbanismo, Cultura, Saneamento, Assistência Social*).
* **Layout (Grid de 2 colunas no Desktop / Empilhado no Mobile):**
  * **Bloco A — Top 5 Áreas com Maior Gasto:**
    * Cards ordenados do 1º ao 5º lugar.
    * Exibe: Nome da Categoria (com ícone intuitivo), Valor Total Pago (`R$`), `% do Orçamento Total` e uma barra de progresso (`ShadCN Progress`).
  * **Bloco B — Top 5 Áreas com Menor Gasto (excluindo categorias zeradas):**
    * Cards ordenados das áreas com menor repasse efetivo.
    * Exibe: Nome da Categoria, Valor Total Pago (`R$`) e `% do Orçamento Total`.
  * **Interatividade:** Clicar em qualquer card de categoria abre um `ShadCN Sheet` (gaveta lateral) mostrando os 5 maiores fornecedores dentro daquela categoria específica.

### Módulo 3: Ranking de Fornecedores & "Raio-X do CNPJ"
* **Objetivo:** Dar transparência sobre quem recebe os recursos públicos.
* **Componentes:**
  * Tabela interativa (`ShadCN Table`) com os **Top 20 Fornecedores** por valor pago no ano.
  * Colunas: Posição, Nome da Empresa, Ramo de Atividade (CNAE via BrasilAPI), Total Pago (`R$`) e Share (`%`).
  * **Tags de Alerta Automático (`ShadCN Badge`):**
    * `Empresa Recente`: se a data de abertura na Receita Federal for inferior a 1 ano da data do primeiro empenho.
  * **Modal de Detalhes (`ShadCN Dialog`):** Ao clicar na empresa, exibe Razão Social, Data de Abertura, Município sede da empresa e a lista dos últimos empenhos com o texto do `historico` original.

### Módulo 4: Rastreador de Emendas Parlamentares
* **Objetivo:** Mostrar o dinheiro extra enviado por deputados estaduais/federais para Bebedouro.
* **Componentes:**
  * Lista de cards limpa contendo: Nome do Parlamentar, Partido/UF, Valor Destinado, Área/Função (ex: Saúde) e Status do Repasse.

### Módulo 5: Rodapé de Credibilidade & Metodologia
* **Objetivo:** Blindagem jurídica e educação cidadã.
* **Conteúdo:** Explicação em linguagem simples da diferença entre *Empenhado, Liquidado e Pago*, data/hora do último processamento e data da última publicação dos CSVs pelo TCESP (ver nota de validação na seção 2.1) e links diretos para os portais oficiais do TCESP e da Prefeitura de Bebedouro.

---

## 5. Estrutura de Pastas Sugerida (Monorepo Simples)

```text
monitor-bebedouro/
├── .github/
│   └── workflows/
│       └── update-data.yml       # Cron diário que roda o Python e commita os JSONs
├── etl/                          # Projeto Python
│   ├── requirements.txt
│   ├── config.py                 # Endpoints, código IBGE 3506102, mapeamento de ícones
│   ├── fetch_tcesp.py            # Coleta receitas e despesas
│   ├── fetch_federal.py          # Coleta emendas parlamentares
│   ├── enrich_cnpj.py            # Consulta BrasilAPI com cache local
│   ├── transform.py              # Agrega Top Mais/Menos categorias e Top Fornecedores
│   └── cache/
│       └── cnpjs.json            # Cache persistente para não repetir chamadas na BrasilAPI
├── web/                          # Projeto Astro + React + Tailwind + ShadCN
│   ├── public/
│   │   └── data/                 # Arquivos JSON finais gerados pelo Python
│   │       ├── summary_2026.json
│   │       ├── categories_2026.json
│   │       ├── suppliers_2026.json
│   │       └── amendments.json
│   ├── src/
│   │   ├── components/
│   │   │   ├── ui/               # Componentes ShadCN
│   │   │   ├── HeroMetrics.astro
│   │   │   ├── CategoryRankings.tsx  # Ilha React (Cards Top Mais / Top Menos + Sheet)
│   │   │   ├── SuppliersTable.tsx    # Ilha React (Tabela + Modal CNPJ)
│   │   │   └── AmendmentsList.astro
│   │   ├── layouts/
│   │   │   └── BaseLayout.astro
│   │   └── pages/
│   │       └── index.astro
│   ├── astro.config.mjs
│   └── package.json
└── README.md
```

---

## 6. Roadmap de Execução (Fases)

* **Fase 1 (Semana 1) — Pipeline de Dados (Python):**
  * Criar os scripts de extração do TCESP para Bebedouro, validar a regra contábil de *Valor Pago* vs. *Empenhado* e gerar os primeiros arquivos `summary_2026.json` e `categories_2026.json`.
* **Fase 2 (Semana 2) — Setup Front-end & Módulos 1 e 2:**
  * Inicializar Astro + Tailwind + ShadCN, conectar nos JSONs locais e construir o Termômetro Financeiro e os Cards de Top Mais / Top Menos Categorias.
* **Fase 3 (Semana 3) — Módulos 3 e 4 + Enriquecimento:**
  * Adicionar integração com BrasilAPI (CNPJs), tabela de fornecedores, modal de detalhes e lista de emendas federais.
* **Fase 4 (Semana 4) — Automação & Deploy:**
  * Configurar GitHub Actions diário, publicar na Cloudflare Pages e validar responsividade no celular.
