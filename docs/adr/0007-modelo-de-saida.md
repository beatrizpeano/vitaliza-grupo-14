# ADR 0007 · Modelo de saída em 60 dias, com separação no tempo e threshold por custo

- **Status:** Proposto (em revisão no PR #5)
- **Data:** 12/12/2026 (desenho revisado depois das revisões de Milena, Beatriz e Vitor)
- **Responsáveis:** Luisa; revisão de Milena, Beatriz e Vitor
- **Componente:** Notebook 04 · `saidas/modelo/`

## Contexto

O enunciado (objetivo 4) pede a probabilidade de cada assinante sair **nos 60 dias seguintes ao corte, até 29/11/2026**, com
regressão logística como referência, árvores de decisão, bagging e boosting, avaliados "com separação no tempo" e sem informação posterior ao corte.
O Slide 4 precisa ainda de um threshold justificado, de precisão e recall e de três clientes reais.

Dois cuidados vêm do contrato: o anual só sai na renovação, e quem desligou a renovação **já avisou**. Uma AUC alta pode vir só de
reconhecer esses casos, sem antecipar ninguém.

A primeira versão do PR #5 previa 92 dias, sorteava treino e teste na mesma coorte (70/30), escolhia o threshold no teste e usava
um custo por ação sem base no enunciado. Além disso, dava números diferentes em outra máquina. As três revisões pediram a mudança.

## Decisão

- **Resposta:** fim da assinatura em até 60 dias depois do corte.
- **Coortes de fim de mês, com variáveis só até a data** (`montar_features`, [ADR 0004](0004-features-por-data-de-corte.md)).
  Treino 31/01, 28/02 e 31/03/2026; validação 31/05; teste 31/07. Uma coorte só entra num papel se a resposta dela era conhecida antes da
  coorte seguinte. O modelo final é refeito com as sete coortes de 31/01 a 31/07 e aplicado em 30/09.
- **Novas variáveis do contrato, conhecidas no corte:** `dias_ate_renovacao` e `renova_60d`.
- **Modelos:** regra "renovação desligada", regressão logística, árvore de decisão (profundidade 4), Random Forest e XGBoost.
  O escolhido é o de maior AUC-PR na validação: XGBoost.
- **Medida honesta:** AUC no grupo difícil (mensais e anuais que renovam em 60 dias, com a renovação ligada).
- **Threshold por plano, escolhido na validação**, pelo maior valor líquido. Os custos são os da seção 03 do enunciado (oferta + contato).
  O LTV vem pela margem: (R$ 27,49 − R$ 4,20) ÷ 6,6% = R$ 352. A reversão de 20% é premissa.
  Resultado: 0,40 no anual (p* 0,36) e 0,70 no mensal (p* 0,52).
- **Segmentos ajustados em cada coorte, na própria data**, com o procedimento do [ADR 0005](0005-segmentacao-regra-e-kmeans.md).
- **Reprodutibilidade:** `n_jobs=1` e semente fixa em todos os modelos; três clientes escolhidos por regra, sem sorteio.

## Alternativas consideradas

- **Uma coorte só, com 70/30 aleatório:** primeira versão do PR #5. Não atende à separação no tempo do enunciado.
- **Regressão logística:** AUC 0,920 no teste, contra 0,928 do XGBoost; no grupo difícil, 0,652 contra 0,679.
- **Random Forest:** AUC 0,926 e 0,674 no grupo difícil, muito perto do XGBoost; ficou atrás na AUC-PR da validação (0,697 contra 0,707).
- **Árvore de decisão:** a mais fácil de ler (quatro regras explicam quase tudo), mas a mais fraca no grupo difícil (0,627).
- **Threshold único de 0,40 com custo de R$ 30:** primeira versão. O custo não vinha do enunciado, e o threshold era escolhido no teste.
- **Usar o CS:** com a mesma reversão, custa R$ 17,60 a mais por contato e não se paga. Precisaria reverter 5,1 pontos a mais que o WhatsApp.

## Consequências

- No teste (julho): AUC 0,928, AUC-PR 0,745 e AUC no grupo difícil de 0,68. Sem as variáveis de contrato, a AUC cai para 0,81.
- Nos thresholds escolhidos: 807 marcados, precisão 96%, recall 53% (80% em Esporádicos + Adormecidos).
- **O modelo encontra quem já avisou, não quem ainda vai avisar.** Em 30/09, 716 ficam acima do corte, e só 15 com a renovação ligada.
  A ação paga se justifica no intervalo entre os dois avisos da loja; para quem não avisou, cabem ações sem custo direto.
- Os 716 cabem no WhatsApp de outubro (teto de 1.500).
- O score superestima a saída quando ela cai (0,145 contra 0,105 no teste). O threshold escolhido na validação absorve parte disso.
- A reversão será trocada pela da análise da campanha de agosto (PR #7). Basta mudar `REVERSAO` e rodar de novo.
- Duas execuções do zero dão o mesmo `resumo_modelo.json` ([ADR 0010](0010-ambiente-e-verificacao.md)).
- O notebook copia `matriz` e `nomear` do notebook 03 ([ADR 0002](0002-notebooks-e-src.md)).

## Fontes

PR #5 e as revisões de Milena, Beatriz e Vitor; `notebooks/04_modelo_saida.ipynb` (a seção 14 lista o que mudou);
`saidas/modelo/resumo_modelo.json`; `decisoes.md` (linhas de 12/12/2026 do notebook 04); enunciado, objetivo 4 e seção 03.
