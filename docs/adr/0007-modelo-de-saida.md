# ADR 0007 · Modelo de saída em 60 dias, com separação no tempo e threshold por custo

- **Status:** Proposto (em revisão no PR #5)
- **Data:** 12/12/2026 (desenho revisado depois de duas rodadas de revisão de Milena, Beatriz e Vitor)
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
- **Novas variáveis do contrato, conhecidas no corte:** `dias_ate_renovacao` (por `src/calendario.py`, que calcula cada cobrança a partir
  do início e tem teste para o dia 31) e `renova_60d`.
- **Sem `curtidas_90d`:** a fonte guarda o total de curtidas de cada post, sem data, e a contagem pode incluir curtidas posteriores ao corte.
  As categorias são codificadas só com as coortes de treino.
- **Modelos:** regra "renovação desligada", regressão logística, árvore de decisão (profundidade 4), Random Forest e XGBoost.
  O escolhido é o de maior AUC-PR na validação: XGBoost.
- **Medida honesta:** AUC no grupo difícil (mensais e anuais que renovam em 60 dias, com a renovação ligada).
- **Threshold por plano, escolhido na validação**, pelo maior valor líquido. Os custos são os da seção 03 do enunciado (oferta + contato).
  LTV pela margem e reversão vêm da campanha de agosto (PR #7): no mensal, LTV R$ 247 e reversão do cupom de 39%
  (5,64 p.p. de queda sobre 14,6% de saída no controle), e o corte fica em 0,50 (p* 0,38).
  No anual, o mês grátis não teve efeito significativo: reversão zero e **nenhuma oferta paga**.
- **Segmentos ajustados em cada coorte, na própria data**, com o procedimento do [ADR 0005](0005-segmentacao-regra-e-kmeans.md).
- **Reprodutibilidade:** `n_jobs=1` e semente fixa em todos os modelos; três clientes escolhidos por regra, sem sorteio.

## Alternativas consideradas

- **Uma coorte só, com 70/30 aleatório:** primeira versão do PR #5. Não atende à separação no tempo do enunciado.
- **Regressão logística:** AUC 0,920 no teste, contra 0,928 do XGBoost; no grupo difícil, 0,652 contra 0,679.
- **Random Forest:** AUC 0,926 e 0,674 no grupo difícil, muito perto do XGBoost; ficou atrás na AUC-PR da validação (0,697 contra 0,707).
- **Árvore de decisão:** a mais fácil de ler (quatro regras explicam quase tudo), mas a mais fraca no grupo difícil (0,627).
- **Threshold único de 0,40 com custo de R$ 30 e reversão de 20%:** primeira versão. Custo e reversão não vinham de dado, e o threshold era escolhido no teste.
- **Manter oferta paga no anual com reversão de 20%:** renderia cerca de R$ 38 mil na validação, mas a campanha não mostrou efeito do mês grátis
  (−5,91 p.p. nos anuais elegíveis, IC95% de −13,7 a +1,9). Fica como hipótese a testar, não como regra.
- **Usar o CS:** com a mesma reversão, custa R$ 17,60 a mais por contato e não se paga. Precisaria reverter 7,6 pontos a mais que o WhatsApp.

## Consequências

- No teste (julho): AUC 0,927, AUC-PR 0,744 e AUC no grupo difícil de 0,68. Sem as variáveis de contrato, a AUC cai para 0,81.
- No mensal, no corte 0,50: 325 marcados, precisão 81%, recall 31% entre os mensais, valor líquido estimado de R$ 13 mil.
- **O modelo encontra quem já avisou, não quem ainda vai avisar.** No grupo difícil, o corte marca poucos e com precisão baixa (34%).
  A ação paga se justifica no intervalo entre os dois avisos da loja; para quem não avisou, cabem ações sem custo direto.
- Em 30/09: 192 mensais acima do corte, todos no WhatsApp de outubro (teto de 1.500). 548 anuais com score ≥ 0,40
  (516 Esporádicos ou Adormecidos) ficam sem oferta paga, com ações sem custo direto.
- O efeito foi medido por push e e-mail; no WhatsApp pode ser outro. Testar o mês grátis no anual é o próximo passo de maior valor.
- O score superestima a saída quando ela cai (0,144 contra 0,105 no teste). O threshold é escolhido com o modelo de jan–mar e aplicado
  ao refeito com jan–jul.
- Duas execuções do zero dão o mesmo `resumo_modelo.json` ([ADR 0010](0010-ambiente-e-verificacao.md)).
- O notebook copia `matriz` e `nomear` do notebook 03 ([ADR 0002](0002-notebooks-e-src.md)).

## Fontes

PR #5 e as revisões de Milena, Beatriz e Vitor; `notebooks/04_modelo_saida.ipynb` (a seção 14 lista o que mudou);
`saidas/modelo/resumo_modelo.json`; `saidas/uplift/` (PR #7); `decisoes.md` (linhas de 12/12/2026 do notebook 04); enunciado, objetivo 4 e seção 03.
