# AGENTS.md

## Filosofia de Desenvolvimento
Você deve priorizar código simples, legível e fácil de manter. Evite qualquer forma de over-engineering.No código utilize sempre o idioma inglês.

## Princípios Obrigatórios
- **KISS (Keep It Simple, Stupid):** Implemente sempre a solução mais simples que resolve o problema atual. Não antecipe requisitos futuros hipotéticos (YAGNI).
- **DRY (Don't Repeat Yourself):** Extraia lógica duplicada apenas quando houver 3 ou mais repetições reais (Regra de Três). Evite abstrações prematuras.
- **Clean Code:**
  - Use nomes descritivos e autoexplicativos para variáveis, funções e classes.
  - Funções devem ser pequenas, puras sempre que possível, e ter uma única responsabilidade.
  - Prefira código explícito a "mágica" ou truques complexos de linguagem.
  - Evite comentários óbvios; o código deve se explicar sozinho. Comente apenas o *porquê* de decisões não triviais.

## O que NÃO fazer (Anti-patterns)
- **NÃO** crie interfaces, factories, builders ou padrões de projeto complexos para classes que têm apenas uma implementação.
- **NÃO** adicione dependências/bibliotecas externas se a tarefa puder ser resolvida de forma simples com a biblioteca padrão.
- **NÃO** refatore código não relacionado à tarefa atual sem ser solicitado.
- **NÃO** crie arquivos ou pastas extras sem real necessidade de organização.

## Fluxo de Trabalho
1. Antes de escrever código, planeje a solução com o menor número possível de arquivos e linhas alteradas.
2. Após implementar, revise seu próprio código perguntando: *"É possível apagar algo ou simplificar esta lógica sem perder funcionalidade?"*
3. Liste o q vc pulou, o q falhou e o q vc assumiu sem checar.

## Agent skills

### Issue tracker

Issues ficam no GitHub Issues do repositório (`gh` CLI). Veja `docs/agents/issue-tracker.md`.

### Domain docs

Layout single-context: `GLOSSARY.md` e `docs/adr/` na raiz. Veja `docs/agents/domain.md`.
