# Contrato dos scores de saída (esquema 1)

Como o modelo de saída (notebook 04, PR #5) entrega os scores ao motor de decisão (PR #10) e ao app com GenAI (PR #9).
A decisão por trás está no [ADR 0007](adr/0007-modelo-de-saida.md).

## Como gerar

Depois de executar o notebook 04 (que treina e salva o modelo), com a `.venv` ativada e na pasta do projeto:

```
python src/modelo_saida.py
```

O comando lê o modelo e o pré-processamento salvos, monta as variáveis de 30/09/2026 (`features.py`), lê os segmentos do notebook 03,
aplica a política e confere o contrato (`validar_lote`). O resultado é idêntico ao lote que o notebook grava.

## Arquivos

| Arquivo | Onde | No git? | Para quem |
|---|---|---|---|
| `modelo_saida_xgb.json` | `saidas/modelo/` | sim | quem precisar pontuar de novo (XGBoost `save_model`) |
| `preprocessamento.json` | `saidas/modelo/` | sim | colunas, ordem, booleanos e categorias do treino |
| `politica.json` | `saidas/modelo/` | sim | limiar, efeitos, custos e premissas da política |
| `efeitos_por_renovacao.csv` | `saidas/modelo/` | sim | efeito da campanha por situação da renovação e por terço de score (agregado) |
| `scores_corte_2026-09-30.parquet` | `dados/processados/` | **não** | motor de decisão: uma linha por ativo, com `user_id` |
| `scores_corte_2026-09-30.meta.json` | `dados/processados/` | não | metadados do lote |
| `app_scores_corte_2026-09-30.json` | `dados/processados/` | não | app: códigos `CASO-00001`… no lugar do `user_id` |
| `app_chave_corte_2026-09-30.parquet` | `dados/processados/` | não | chave código → `user_id`, só para quem opera o envio |
| `app_variaveis_corte_2026-09-30.parquet` | `dados/processados/` | não | app: a matriz do modelo (colunas do `preprocessamento.json`) por código, sem `user_id`; o app roda o XGBoost salvo sobre ela a cada consulta |

Os arquivos individuais ficam fora do git porque `dados/` está no `.gitignore` ([ADR 0001](adr/0001-dados-em-camadas.md)).

## Lote (`scores_corte_2026-09-30.parquet`)

| Coluna | Tipo | Significado |
|---|---|---|
| `user_id` | texto | identificador do assinante; único |
| `plano` | `mensal` ou `anual` | plano no corte |
| `segmento` | texto | segmento do notebook 03 em 30/09 |
| `score_churn` | 0 a 1 | chance de sair até 29/11/2026, sem calibração; usar para ordenar e comparar com o limiar |
| `renovacao_desligada` | booleano | já desligou a renovação no corte |
| `dias_ate_renovacao` | inteiro | dias até a próxima cobrança (`src/calendario.py`) |
| `renova_60d` | booleano | a próxima cobrança cai em até 60 dias |
| `limiar` | 0 a 1 ou vazio | limiar de oferta paga do plano; vazio = plano sem oferta paga (anual) |
| `elegivel_acao` | booleano | mensal com a renovação ligada |
| `elegivel_oferta_paga` | booleano | elegível a ação e `score_churn` ≥ `limiar` |
| `motivo` | texto | `elegível à oferta paga`, `abaixo do limiar: só ação sem oferta paga`, `renovação já desligada` ou `plano sem efeito comprovado` |

Garantias conferidas por `validar_lote` e por `tests/test_modelo_saida.py`: `user_id` único; cobertura dos 14.753 ativos;
score entre 0 e 1; nenhum anual e nenhuma renovação desligada elegível a oferta paga.

Metadados (`.meta.json` e cabeçalho do JSON do app): `esquema` (1), `modelo` (`XGBoost`), `commit` (o `HEAD` do repositório
no momento da geração), `corte` (`2026-09-30`), `horizonte_dias` (60) e `politica`.

## Visão do app (`app_scores_corte_2026-09-30.json`)

```
{"esquema": 1, "modelo": "XGBoost", "commit": "...", "corte": "2026-09-30", "horizonte_dias": 60, "politica": "retencao_v1_proposta",
 "perfis": [{"codigo": "CASO-00001", "segmento": "...", "plano": "mensal", "score": 0.998, "limiar": 0.179,
             "renovacao_desligada": true, "elegivel_acao": false, "elegivel_oferta_paga": false}, ...]}
```

Os códigos seguem a ordem do score (CASO-00001 = maior score). `limiar` é `null` no anual.

## Política (`politica.json`), proposta ao grupo

| Regra | Valor |
|---|---|
| Elegível a ação | mensal com a renovação ligada |
| Elegível a oferta paga | elegível a ação e score ≥ limiar (início do terço de maior score entre os mensais com renovação ligada); o motivo principal é o orçamento: os R$ 40 mil não cobrem o cupom para todos os elegíveis (cerca de 1.100 cupons), e o score decide quem fica com ele; no terço alto a queda absoluta estimada também foi maior, embora os intervalos se sobreponham |
| Efeito | queda absoluta medida entre os de renovação ligada: cupom 6,0 p.p., desafio 4,1 p.p.; padrão conservador (Bonferroni): 3,4 e 1,3 p.p. |
| Custo esperado | contato (R$ 0,01: e-mail a R$ 0,01, push com custo desprezível, seção 03) + oferta × resgate (R$ 35,91 no cupom; desafio sem oferta) |
| Reserva no orçamento | contato + oferta inteira (R$ 35,92 no cupom), contra R$ 40 mil por mês |
| Canal | push e e-mail; WhatsApp (R$ 0,40, teto de 1.500) e CS (R$ 18, teto de 300) só como cenário |
| Ação | a de maior valor; com resgate de 25%, o desafio; o cupom só supera o desafio com resgate abaixo de 14% |

## O que muda nos consumidores

- **Motor de decisão (PR #10):** ler o parquet; considerar só `elegivel_acao`; oferecer cupom só a `elegivel_oferta_paga`;
  usar os efeitos da renovação ligada (`efeitos_por_renovacao.csv`) em vez do efeito médio do plano; o `threshold=0.0` padrão
  passa a ser o `limiar` do lote.
- **App (PR #9):** aceitar `limiar` nulo e os campos `renovacao_desligada`, `elegivel_acao` e `elegivel_oferta_paga`; usar a
  elegibilidade do lote antes de comparar desafio e cupom.
- **Caso integrado** (notebook 04, seção 13): quatro clientes reais, um de cada situação, com a ação, o canal, o custo esperado e a
  reserva esperados em cada cenário de resgate. Os dois consumidores devem chegar às mesmas decisões.
