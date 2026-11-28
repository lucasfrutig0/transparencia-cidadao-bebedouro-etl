# Transparência Cidadão - Bebedouro

Monitoramento cidadão das finanças públicas do município de Bebedouro-SP, construído a partir de dados oficiais publicados pelo TCESP, pelo Portal da Transparência Federal e pela BrasilAPI.

## Language

**Transparência Cidadão - Bebedouro**:
O produto: uma interface pública que traduz os dados contábeis municipais em informação compreensível para controle social.
_Avoid_: Monitor Cidadão Bebedouro (nome usado no PRD)

**Valor Pago**:
A despesa efetivamente saída do caixa, registrada pelo TCESP como Valor Pago. É a métrica principal de gasto do produto.
_Avoid_: despesa total, empenhado (quando o sentido é saída de caixa)

**Empenhado**:
A reserva orçamentária de uma despesa, anterior ao pagamento. Não representa saída de caixa.
_Avoid_: gasto, despesa paga

**Fornecedor**:
Pessoa física ou jurídica, identificada por CNPJ ou CPF, que recebe recursos públicos do município.
_Avoid_: empresa, contratado

**Emenda parlamentar**:
Recurso enviado por deputado estadual ou federal ao município, fora da arrecadação própria.
_Avoid_: repasse, transferência (quando o sentido é uma emenda específica)

**Categoria**:
Agrupamento de despesas pela função orçamentária do TCESP, como Saúde, Educação ou Urbanismo. É a dimensão usada no filtro de categorias do produto.
_Avoid_: subfunção (quando usada sozinha como sinônimo de categoria)
