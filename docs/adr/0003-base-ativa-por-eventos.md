# ADR 0003 · Base ativa reconstruída por períodos pagos e eventos

- **Status:** Aceito
- **Data:** 25/10/2026; atualizado em 12/12/2026 (critério de contas internas)
- **Responsáveis:** Beatriz (plano executado com Claude); Vitor (critério de contas internas, revisão complementar)
- **Componente:** Notebook 01 · `assinaturas_periodos.parquet`, `serie_mensal.parquet`

## Contexto

O `assinaturas.csv` é um retrato de 01/10/2026: o `status_atual` diz como cada assinatura estava naquele dia, não em datas anteriores.
Para medir quem estava ativo em 30/06 e quem saiu depois, é preciso reconstruir o passado. Além disso, os eventos e pagamentos das lojas estão em UTC
e os do site em horário de Brasília (21.951 eventos mudam de dia na conversão), e 60 assinaturas são contas internas.

## Decisão

- Cada assinatura vira um período pago, de `inicio` a `data_fim`. Conferido nos eventos: `inicio` = dia do `assinatura_iniciada` (27.383 de 27.383); `data_fim` = dia da `assinatura_expirada` (17.830 de 17.830) ou do `reembolso` (72 de 72).
- **Ativo no fim do corte:** início pago até o corte e fim ausente ou posterior. **Ativo no início do mês M:** começou antes do dia 1 e terminou no dia 1 ou depois. **Saída:** fim do período, e não o desligamento da renovação.
- Todos os horários são convertidos para Brasília antes de qualquer filtro de data.
- Contas internas são excluídas pelo domínio do e-mail (`@vitaliza.com.br`): 60 de 32.643 assinaturas.
- Cobranças duplicadas são removidas (1.941 de 165.548), mantendo a primeira cópia.

## Alternativas consideradas

- **Usar `status_atual`:** descartada; só vale para 01/10/2026.
- **Outras três regras de "ativo no início do mês":** testadas e descartadas. A regra escolhida foi a única de quatro variantes que reproduz todos os números do enunciado.
- **Contas internas pelo plano `cortesia`:** substituída em 12/12. O domínio do e-mail não depende do plano. Os dois critérios excluem o mesmo conjunto hoje.

## Consequências

- Os números da base batem com os do enunciado, o que dá confiança nas etapas seguintes.
- Um anual que desliga a renovação continua ativo até a data de fim. Isso separa "avisou que vai sair" de "saiu", e é a base do calendário do contrato no modelo de saída (notebook 04, em revisão no PR #5).
- 8 chargebacks com data diferente da `data_fim` ficam marcados, sem alteração. O dicionário não diz se chargeback encerra a assinatura.

## Fontes

`decisoes.md` (linhas de 25/10/2026 e de 12/12/2026 sobre contas internas); notebook 01; `docs/metodologia.md` (item 1).
