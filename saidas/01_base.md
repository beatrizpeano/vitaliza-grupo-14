# Objetivo 1 · Contar e medir a base

Gerado por `notebooks/01_contar_e_medir_a_base.ipynb`. Arquivos usados: usuarios, assinaturas, eventos_assinatura e pagamentos.
Decisões de limpeza em `decisoes.md`.

## Regras usadas

- **Pagante ativo**: entre a primeira cobrança (`inicio`) e o fim (`data_fim` = dia da expiração ou do reembolso). Teste grátis não conta; renovação desligada, cancelamento pelo site e carência continuam ativos até a expiração.
- **Ativo no início do mês M**: começou antes do dia 1 de M e terminou no dia 1 ou depois.
- **Perda no mês M**: ativo no início de M com fim dentro de M. **Churn** = perdas ÷ ativos no início do mês.
- Fora da base: 60 assinaturas `cortesia`/`interno` (contas da Vitaliza, sem pagamentos).
- Horários convertidos para Brasília (lojas em UTC, site em Brasília).

## Conferência com o enunciado

Bate em **20 de 20** indicadores.

| indicador | enunciado | calculado | bate? |
|---|---|---|---|
| Ativos em 30/09/2026 | 14.753 | 14.753 | sim |
| % plano anual no corte | 57,0 | 57,0 | sim |
| % plano mensal no corte | 43,0 | 43,0 | sim |
| % App Store no corte | 36,6 | 36,6 | sim |
| % Google Play no corte | 33,6 | 33,6 | sim |
| % cartão (site) no corte | 20,3 | 20,3 | sim |
| % Pix (site) no corte | 9,5 | 9,5 | sim |
| Ativos no início de jan/2025 | 8.540 | 8.540 | sim |
| Ativos no início de abr/2026 | 14.237 | 14.237 | sim |
| Ativos no início de set/2026 | 14.319 | 14.319 | sim |
| Perdas em abr/2026 | 1.154 | 1.154 | sim |
| Churn abr/2026 (%) | 8,1 | 8,1 | sim |
| Churn ago/2026 (%) | 5,9 | 5,9 | sim |
| Churn set/2026 (%) | 5,0 | 5,0 | sim |
| Churn médio 2025 (%) | 5,6 | 5,6 | sim |
| Churn médio jan-set/2026 (%) | 6,6 | 6,6 | sim |
| Fins de assinatura jun-set/2026 | 3.389 | 3.389 | sim |
|   pela loja | 2.271 | 2.271 | sim |
|   pelo site | 1.118 | 1.118 | sim |
| Perdas da série jun-set/2026 (dicionário, seção 11) | 3.362 | 3.362 | sim |

## Retrato do corte (30/09/2026): 14.753 pagantes ativos

| recorte | grupo | assinantes | % |
|---|---|---|---|
| plano | anual | 8.478 | 57,5% |
| plano | mensal | 6.275 | 42,5% |
| canal | app_store | 5.395 | 36,6% |
| canal | google_play | 4.964 | 33,6% |
| canal | web_cartao | 2.994 | 20,3% |
| canal | web_pix | 1.400 | 9,5% |

## Série mensal (total)

| mes | ativos_inicio | perdas | churn_pct |
|---|---|---|---|
| 2025-01 | 8.540 | 534 | 6,3% |
| 2025-02 | 9.418 | 529 | 5,6% |
| 2025-03 | 10.014 | 552 | 5,5% |
| 2025-04 | 10.577 | 522 | 4,9% |
| 2025-05 | 10.937 | 543 | 5,0% |
| 2025-06 | 11.317 | 562 | 5,0% |
| 2025-07 | 11.640 | 679 | 5,8% |
| 2025-08 | 11.811 | 774 | 6,6% |
| 2025-09 | 12.020 | 704 | 5,9% |
| 2025-10 | 12.413 | 742 | 6,0% |
| 2025-11 | 12.771 | 723 | 5,7% |
| 2025-12 | 13.023 | 695 | 5,3% |
| 2026-01 | 13.140 | 959 | 7,3% |
| 2026-02 | 13.728 | 830 | 6,0% |
| 2026-03 | 14.111 | 989 | 7,0% |
| 2026-04 | 14.237 | 1.154 | 8,1% |
| 2026-05 | 14.119 | 1.026 | 7,3% |
| 2026-06 | 14.102 | 866 | 6,1% |
| 2026-07 | 14.059 | 948 | 6,7% |
| 2026-08 | 14.032 | 834 | 5,9% |
| 2026-09 | 14.319 | 714 | 5,0% |

## Churn médio por plano e por canal

Média simples das taxas mensais, como no enunciado. "variação" = 2026 menos 2025, em pontos percentuais.

| grupo | ativos set/26 | churn 2025 | churn jan-set 2026 | variação (p.p.) |
|---|---|---|---|---|
| canal_cobranca: app_store | 5.228 | 5,4% | 6,0% | +0,6 |
| canal_cobranca: google_play | 4.810 | 5,4% | 6,7% | +1,4 |
| canal_cobranca: web_cartao | 2.920 | 6,1% | 7,2% | +1,1 |
| canal_cobranca: web_pix | 1.361 | 6,2% | 7,3% | +1,1 |
| plano: anual | 8.369 | 2,6% | 3,3% | +0,7 |
| plano: mensal | 5.950 | 9,0% | 10,8% | +1,9 |
| tipo_canal: loja | 10.038 | 5,4% | 6,3% | +1,0 |
| tipo_canal: site | 4.281 | 6,2% | 7,3% | +1,1 |
| total: total | 14.319 | 5,6% | 6,6% | +1,0 |

## Arquivos gerados

- `dados/processados/assinaturas_periodos.parquet`: 32.583 assinaturas (uma linha cada), com início pago, fim, plano e canal.
- `dados/processados/serie_mensal.parquet`: 189 linhas (total, plano, canal e loja/site x 21 meses).
