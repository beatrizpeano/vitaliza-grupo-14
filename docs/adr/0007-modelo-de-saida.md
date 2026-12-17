# ADR 0007 · Modelo de saída em 60 dias, com separação no tempo, e política de intervenção pela campanha

- **Status:** Aceito (PR #5 incorporado em 12/12/2026; a política é a usada pelo motor de decisão, PRs #10 e #12, e pelo app, PR #9)
- **Data:** 12/12/2026 (desenho revisado depois de três rodadas de revisão de Milena, Beatriz e Vitor)
- **Responsáveis:** Luisa; revisão de Milena, Beatriz e Vitor
- **Componente:** Notebook 04 · `src/modelo_saida.py` · `saidas/modelo/` · lote em `dados/processados/`

## Contexto

O enunciado (objetivo 4) pede a probabilidade de cada assinante sair **nos 60 dias seguintes ao corte, até 29/11/2026**, com
regressão logística como referência, árvores de decisão, bagging e boosting, avaliados "com separação no tempo" e sem informação posterior ao corte.
O Slide 4 precisa ainda de um threshold justificado, de precisão e recall e de três clientes reais.

Dois cuidados vêm do contrato: o anual só sai na renovação, e quem desligou a renovação **já avisou**. Uma AUC alta pode vir só de
reconhecer esses casos, sem antecipar ninguém.

O score também alimenta o motor de decisão (PR #10) e o app com GenAI (PR #9). Os três precisam da mesma regra para decidir quem
recebe ação e oferta paga, e do mesmo arquivo de scores.

## Decisão

- **Resposta:** fim da assinatura em até 60 dias depois do corte.
- **Coortes de fim de mês, com variáveis só até a data** (`montar_features`, [ADR 0004](0004-features-por-data-de-corte.md)).
  Treino 31/01, 28/02 e 31/03/2026; validação 31/05; teste 31/07. Uma coorte só entra num papel se a resposta dela era conhecida antes da
  coorte seguinte. O modelo final é refeito com as sete coortes de 31/01 a 31/07 e aplicado em 30/09.
- **Variáveis do contrato, conhecidas no corte:** `dias_ate_renovacao` (por `src/calendario.py`, com teste para o dia 31) e `renova_60d`.
  `curtidas_90d` fica fora (as curtidas não têm data). As categorias são codificadas só com as coortes de treino.
- **Modelos:** regra "renovação desligada", regressão logística, árvore de decisão (profundidade 4), Random Forest e XGBoost.
  O escolhido é o de maior AUC-PR na validação: XGBoost.
- **Medida honesta:** AUC no grupo difícil (mensais e anuais que renovam em 60 dias, com a renovação ligada).
- **Política de intervenção pelo efeito medido na campanha de agosto**, separado pela situação da renovação e pelo score em 09/08:
  - elegível a ação: mensal com a renovação ligada;
  - elegível a oferta paga: elegível a ação e no terço de maior score entre os mensais com renovação ligada (limiar 0,179 em 30/09);
    o motivo principal é o orçamento: os R$ 40 mil não cobrem o cupom para todos os elegíveis (cerca de 1.100 cupons), e o score decide quem fica com ele; no terço alto a queda absoluta estimada também foi maior, embora os intervalos se sobreponham;
  - valor = queda absoluta da saída × LTV − (contato + oferta × resgate), com o limite inferior com Bonferroni como padrão;
  - reserva no orçamento = contato + oferta inteira; canal push e e-mail, onde o efeito foi medido, com contato de R$ 0,01 (seção 03).
- **Exportação:** modelo (`save_model` do XGBoost), pré-processamento (colunas, ordem e categorias) e política salvos juntos em
  `saidas/modelo/`. O lote de 30/09 sai de `python src/modelo_saida.py`, fora do git, no contrato de [`docs/contrato_scores.md`](../contrato_scores.md).
- **Segmentos ajustados em cada coorte, na própria data**, com o procedimento do [ADR 0005](0005-segmentacao-regra-e-kmeans.md).
- **Reprodutibilidade:** `n_jobs=1` e semente fixa em todos os modelos; clientes escolhidos por regra, sem sorteio.

## Alternativas consideradas

- **Uma coorte só, com 70/30 aleatório:** primeira versão do PR #5. Não atende à separação no tempo do enunciado.
- **Regressão logística:** AUC 0,919 no teste, contra 0,927 do XGBoost; no grupo difícil, 0,647 contra 0,677.
- **Random Forest:** AUC 0,925 e 0,670 no grupo difícil, muito perto do XGBoost; ficou atrás na AUC-PR da validação (0,693 contra 0,702).
- **Árvore de decisão:** a mais fácil de ler (quatro regras explicam quase tudo), mas a mais fraca no grupo difícil (0,627).
- **Threshold por valor com reversão relativa de 39% para todos os mensais** (segunda versão): a campanha mostrou que o efeito é zero em
  quem já desligou a renovação (100% de saída no controle e no cupom). Aplicar 39% a eles superestimava o valor justamente onde a oferta era dada.
- **Cupom como ação padrão:** só supera o desafio se menos de 14% dos contatados usarem o cupom. Com o resgate desconhecido, o desafio é o padrão
  e o cupom fica como cenário (resgate de 10%).
- **Oferta paga no anual:** o efeito do mês grátis foi inconclusivo (−5,91 p.p. nos 1.225 anuais que podiam renovar, IC95% de −13,7 a +1,9).
  Tratado como zero para oferta paga, até um teste no canal certo.
- **WhatsApp ou CS:** o efeito não foi medido nesses canais. Ficam como cenário.

## Consequências

- No teste (julho): AUC 0,927, AUC-PR 0,744 e AUC no grupo difícil de 0,677. Sem as variáveis de contrato, a AUC cai para 0,81.
  No corte de referência 0,50: precisão de 81% e recall de 31% entre os mensais.
- Entre os mensais com renovação ligada, o terço de maior score teve 18,5% de saída no teste, contra 7,4% nos outros dois terços.
- Em 30/09: 6.107 mensais elegíveis a ação (desafio por push e e-mail; custo esperado de R$ 61), dos quais 2.036 acima do limiar.
  Com 10% de resgate, 1.112 cupons cabem nos R$ 40 mil. 700 clientes com renovação desligada e score ≥ 0,50 e os 8.478 anuais ficam sem oferta paga.
- O score superestima a saída quando ela cai (0,144 contra 0,105 no teste). A calibração de Platt ajustada na validação corrige a média;
  como a política não multiplica o score, o lote exporta o score sem calibrar.
- O motor de decisão (PRs #10 e #12, incorporados em 13/12) e o app (PR #9, incorporado em 16/12) leem o lote e a política deste PR, pelo contrato.
  Depois deste ADR, o motor acrescentou regras próprias, registradas no `decisoes.md` e na metodologia: controle sorteado de 1.600 mensais e piloto de canais adiado (PR #15),
  custo de IA medido (PR #18) e o grupo "não acordar" para os anuais com a renovação desligada (PRs #21 e #22).
- **Política vigente em 30/09 (cenário base do motor),** que substitui os números históricos acima: 6.107 mensais elegíveis à ação, dos quais
  4.507 recebem o desafio e 1.600 ficam no controle sorteado; 2.082 anuais com a renovação desligada no grupo "não acordar" (exclusão prudencial,
  sem contato); 7 anuais no teste do plano de treino e 8 no controle, só como demonstração operacional, sem disparo real. O limiar 0,179 vale só para
  a oferta paga (cupom), não para toda intervenção; no cenário base (resgate de 25%), o desafio vale mais que o cupom e todos os tratados recebem o desafio.
- Duas execuções do zero dão o mesmo `resumo_modelo.json` e o mesmo modelo salvo ([ADR 0010](0010-ambiente-e-verificacao.md)).
  `tests/test_modelo_saida.py` confere o contrato.
- O notebook copia `matriz` e `nomear` do notebook 03 ([ADR 0002](0002-notebooks-e-src.md)).

## Fontes

PR #5 e as revisões de Milena, Beatriz e Vitor; `notebooks/04_modelo_saida.ipynb` (a seção 14 lista o que mudou);
`saidas/modelo/` (`resumo_modelo.json`, `politica.json`, `efeitos_por_renovacao.csv`); `saidas/uplift/` (PR #7);
`decisoes.md` (linhas de 12/12/2026 do notebook 04); enunciado, objetivo 4 e seção 03.
