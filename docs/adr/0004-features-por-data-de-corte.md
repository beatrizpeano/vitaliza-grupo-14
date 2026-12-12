# ADR 0004 · Features por data de corte, só no período pago, sem vazamento

- **Status:** Aceito
- **Data:** 07/11/2026; revisado em 10/12/2026 (medidas no período pago) e em 12/12/2026 (uso do app só com meses completos, PR #8)
- **Responsáveis:** Beatriz (plano executado com Claude); a correção de 10/12 veio da devolutiva da entrega parcial
- **Componente:** `src/features.py`, notebook 02 · `features_corte_2026-06-30.parquet`, `features_corte_2026-09-30.parquet`

## Contexto

As mesmas variáveis precisam ser calculadas em duas datas: em 30/09/2026, para descrever e segmentar a base atual, e em 30/06/2026,
para ver o que aconteceu depois com cada perfil (saída em jul–set). Se uma variável de junho usar algo posterior a 30/06, a comparação vaza informação do futuro.
Na entrega parcial, as taxas eram divididas pela janela inteira de 90 dias: quem tinha acabado de assinar parecia usar pouco (0,78 treino/semana).

## Decisão

- `montar_features(corte)` calcula tudo com dados até o fim do dia do corte, numa janela de 90 dias que inclui o corte.
- Treinos, minutos, dias ativos e % ao ar livre são medidos **só no período pago** (de `inicio_pago` ao corte); o teste grátis fica fora. Aberturas do app usam só meses completos até o corte e são divididas pelos meses em que a pessoa já pagava:
  num corte no meio do mês, o mês corrente fica de fora, porque o arquivo é mensal e traria aberturas posteriores (PR #8, `tests/test_features.py`).
- Registros posteriores ao corte são removidos (273 amizades e 122 posts após 30/09).
- `dias_sem_treinar` tem teto de 180 dias. Vazios são tratados no uso, não na fonte (ver [ADR 0005](0005-segmentacao-regra-e-kmeans.md)).
- Na coorte de junho, a resposta `saiu_jul_set` = fim da assinatura até 30/09/2026. Ela é desfecho e nunca entra como variável.

## Alternativas consideradas

- **Janela inteira de 90 dias para todos:** usada na entrega parcial e substituída em 10/12; subestimava quem tinha acabado de chegar.
- **Taxa "desde que assinou", incluindo o teste grátis:** descartada; inflava os novos (2,9 treinos/semana).
- **Um único corte:** descartada; sem a coorte de junho não há como observar saída depois das variáveis.

## Consequências

- As mesmas definições valem em qualquer corte: o notebook 04 as calcula em fins de mês de janeiro a setembro, e a análise da campanha (PR #7), em 09/08.
  Em cortes de fim de mês, a correção do PR #8 não muda nenhum valor; em 09/08, muda 12.261 de 14.074.
- Coorte de 30/06: 14.059 ativos e 2.343 saídas (16,7%). Base de 30/09: 14.753 ativos.
- Limite conhecido: o uso do app é mensal, e no primeiro mês entram as aberturas da semana de teste (79% dos Recém-chegados). Está marcado no `decisoes.md`.
- As definições de cada coluna estão no [dicionário de variáveis](../dicionario_variaveis.md).

## Fontes

`decisoes.md` (07/11, 12/11, 10/12, 11/12 e 12/12/2026); `src/features.py`; `tests/test_features.py`; notebook 02 (célula que grava as features); `docs/dicionario_variaveis.md`.
