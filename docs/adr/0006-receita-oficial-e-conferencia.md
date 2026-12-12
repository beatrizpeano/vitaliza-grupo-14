# ADR 0006 · Receita oficial pelo contrato vigente, com conferência independente

- **Status:** Aceito
- **Data:** 12/12/2026
- **Responsáveis:** Vitor (método oficial, PR #2); Milena (conferência e decisão registrada, PR #3); revisão de Beatriz
- **Componente:** `src/receita.py`, `src/receita_conferencia.py`, `src/validar_receita.py`, `src/comparar_receitas.py`, notebook 03

## Contexto

A primeira versão do notebook 03 calculava a receita pelo preço de tabela (R$ 39,90 no mensal e R$ 299,90 ÷ 12 no anual).
Isso escondia os anuais pagos a R$ 239,90 e tratava uma cobrança revertida como receita. Dois integrantes chegaram, em paralelo, a dois métodos de cálculo pelo pagamento efetivo.

## Decisão

- **Número oficial: R$ 405.500,81 por mês** (líquido das taxas de canal), em 30/09/2026, para os 14.753 ativos, calculado por `receita.py`.
  Método: a cobrança aprovada da mesma conta, canal e dia local do último início ou renovação do contrato vigente; o anual é dividido por 12; uma reversão integral comprovada vale zero.
- **Conferência independente** (`receita_conferencia.py`): último pagamento aprovado dentro do ciclo. Chega a R$ 404.391,23 em 14.719 contas.
- `comparar_receitas.py` mostra que os dois métodos dão valores idênticos nas 14.719 contas em comum. A diferença de R$ 1.109,59 vem de 32 contas com o ciclo vencido e cobrança recusada e de 2 com estorno pendente.
- Taxas por canal: 15% nas lojas, 3,5% no cartão e 0,99% no Pix Automático.

## Alternativas consideradas

- **Preço de tabela:** descartado; superestima a receita e ignora reversões.
- **Usar a conferência como número oficial:** descartado; deixa 34 contas sem valor e o total não cobre a base.
- **Manter os dois números no deck:** descartado; seriam duas versões da mesma conclusão.

## Consequências

- O notebook 03 interrompe a execução se a receita não cobrir toda a base, para não publicar total parcial.
- Os 32 assinantes em nova tentativa de cobrança viram um achado para o deck: risco de saída **involuntária**, que se trata com cobrança, não com campanha de retenção.
- A receita por assinante (R$ 27,49) alimenta o LTV do modelo de saída ([ADR 0007](0007-modelo-de-saida-xgboost.md)).
- O indicador é uma estimativa mensal equivalente; não é caixa recebido, receita contábil nem lucro.
- `tests/` cobre os dois cálculos ([ADR 0010](0010-ambiente-e-verificacao.md)).

## Fontes

`decisoes.md` (12/12/2026, receita); `docs/revisao_financeira_milena.md`; `docs/metodologia.md` ("Receita"); PRs #2, #3 e #4.
