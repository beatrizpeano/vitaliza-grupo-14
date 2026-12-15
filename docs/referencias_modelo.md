# Referências do modelo de saída para o deck

Onde está cada número do modelo que o deck usa, a história do threshold, onde o modelo erra e o que mudou depois das revisões.
Atende ao item obrigatório do roteiro: "threshold, precisão e recall tirados [...] do modelo de vocês, com a indicação de onde estão
no notebook (célula ou gráfico)".

**Como ler as referências.** "§11 · [19]" é a seção 11 do [notebook 04](../notebooks/04_modelo_saida.ipynb), célula de código
número 19 (o número entre colchetes ao lado da célula quando o notebook roda de cima a baixo). Cada número também está em
[`saidas/modelo/resumo_modelo.json`](../saidas/modelo/resumo_modelo.json), na chave indicada. Os gráficos estão em `saidas/modelo/`.

O teste é a coorte de 31/07/2026 (14.032 assinantes, 1.469 saídas em 60 dias), com o modelo treinado só em jan–mar. A aplicação é
em 30/09/2026 (14.753 ativos), com o modelo final refeito em jan–jul.

## 1 · Números por slide

### Slide 2 · Quem cancela (risco por segmento)

Tamanho e churn dos segmentos vêm do notebook 03 (segmentação). O notebook 04 acrescenta o risco previsto e o acerto do modelo em cada segmento.

| Número | Valor | Onde |
|---|---|---|
| Saída em 60 dias no teste, por segmento | Adormecidos 20,7%; Esporádicos 14,1%; Recém-chegados 11,6%; Ao ar livre 6,4%; Em casa 6,2% | §11 · [18]; `por_segmento_teste` |
| AUC por segmento no teste | Adormecidos 0,99; Esporádicos 0,96; Ao ar livre e Em casa 0,87; Recém-chegados 0,85 | §11 · [18]; `por_segmento_teste` |
| Recall no corte 0,50, por segmento | Adormecidos 87%; Esporádicos 70%; Em casa 31%; Ao ar livre 30%; Recém-chegados 29% | §11 · [18]; `por_segmento_teste` |
| Score médio em 30/09, por segmento | Adormecidos 0,19; Esporádicos 0,16; Recém-chegados 0,15; Ao ar livre 0,09; Em casa 0,08 | §12 · [20]; `aplicacao_30_09` |
| Elegíveis a ação e a oferta paga em 30/09, por segmento | Recém-chegados 1.809 e 1.073; Ao ar livre 2.032 e 556; Em casa 1.838 e 255; Esporádicos 385 e 110; Adormecidos 43 e 42 | §12 · [20]; `aplicacao_30_09` |

### Slide 4 · A recomendação (modelo, threshold, precisão e recall, clientes)

| Número | Valor | Onde |
|---|---|---|
| Modelo escolhido | XGBoost, pelo maior AUC-PR na validação (0,702), 406 árvores | §4 · [6]; `validacao`, `desenho.arvores_xgboost` |
| AUC no teste | XGBoost 0,927; Random Forest 0,925; logística 0,919; árvore 0,916; regra "renovação desligada" 0,695 | §5 · [8] e gráfico `modelo_roc_pr.png` (§5 · [9]); `teste` |
| AUC-PR no teste | XGBoost 0,744 (acaso: 0,105) | §5 · [8]; `teste` |
| AUC no grupo difícil (quem ainda não avisou) | 0,677 | §5 · [8]; `teste.XGBoost.auc_roc_grupo_dificil` |
| AUC sem as variáveis de contrato | 0,812 | §7 · [12]; `sem_variaveis_de_contrato` |
| **Limiar da política (oferta paga)** | **0,179**: início do terço de maior score entre os mensais com a renovação ligada em 30/09 | §10 · [15]; `politica.limiar.mensal` |
| **Precisão da oferta paga (terço alto), no teste** | **18,5%** (340 dos 1.837 marcados saíram) | §11 · [19]; `metricas_politica_teste` |
| **Recall da oferta paga, no teste** | **56%** das saídas dos mensais com a renovação ligada; 40% de todas as saídas de mensais | §11 · [19]; `metricas_politica_teste` |
| Precisão e recall da ação (todos os mensais com a renovação ligada) | 11,1% e 73% das saídas de mensais | §11 · [19]; `metricas_politica_teste` |
| Saída no terço alto contra o resto, no teste | 18,5% contra 7,4% | §11 · [16]; `politica_no_teste` |
| Referência: corte 0,50, mensais | precisão 81%, recall 31% | §11 · [16] e [19]; `corte_050_teste` |
| Matriz de confusão (corte 0,50 e terço alto) | gráfico | §11 · [17], `modelo_matriz_confusao.png` |
| Alcance em 30/09 | 6.107 elegíveis a ação; 2.036 a oferta paga; 1.112 cupons cabem nos R$ 40 mil com 10% de resgate | §12 · [20]; `elegiveis` |
| Quem fica de fora em 30/09 | 168 mensais com a renovação desligada (700 com score ≥ 0,50 em todos os planos) e 8.478 anuais | §12 · [20] e §15 · [22]; `elegiveis`, `aplicacao_30_09` |
| Clientes reais | u_b8a44aac (Adormecidos, mensal, 0,647, acima do limiar); u_938e551b (Em casa, mensal, 0,179, logo abaixo); u_9e808989 (Ao ar livre, mensal, 0,998, renovação desligada); u_b1c7bbbc (Adormecidos, anual, 0,993) | §13 · [21]; `caso_integrado`, `caso_integrado_decisao` |

**Por que a precisão da oferta paga é baixa (18,5%) e isso não é um problema.** A oferta paga não é escolhida pelo acerto do score:
ela vai para quem a campanha de agosto mostrou que muda de ideia (mensais com a renovação ligada), e o score só decide quem fica com
o cupom quando o orçamento não cobre todos. Os 81,5% marcados que ficariam de qualquer jeito são o custo dessa escolha. É por isso que o
desafio, sem custo de oferta, é a ação padrão com 25% de resgate, e o cupom só compensa se menos de 14% o usarem (§10 · [15];
`resgate_empate_cupom_desafio`).

### Slide 5 · Plano e métricas (efeitos usados no ROI)

| Número | Valor | Onde |
|---|---|---|
| Efeito do cupom, mensais com a renovação ligada | −6,0 p.p. (11,7% → 5,7%); limite inferior com Bonferroni 3,4 p.p. | §9 · [14]; `efeitos_campanha`; `saidas/modelo/efeitos_por_renovacao.csv` |
| Efeito do desafio, mesmo grupo | −4,1 p.p.; limite inferior 1,3 p.p. | §9 · [14]; `efeitos_campanha` |
| Efeito em quem já desligou a renovação | zero: 100% saíram no controle (48) e com cupom (50) | §9 · [14]; `efeitos_campanha` |
| Efeito no terço alto de score | cupom −8,6 p.p.; desafio −6,0 p.p. | §9 · [14]; `efeitos_campanha` |
| Valor por contato e empate cupom × desafio | cupom só compensa com resgate abaixo de 14% | §10 · [15]; `valor_por_contato`, `resgate_empate_cupom_desafio` |
| LTV de margem | mensal R$ 246,62; anual R$ 620,94 | §10 · [15]; `politica.ltv` (fonte: `saidas/uplift/ltv_por_plano.csv`) |

Contatos, custos e valor líquido de cada cenário são do motor de decisão (`src/motor_decisao.py`, `saidas/decisao/cenarios.csv`), não do
notebook 04. O PR #15 muda esses números (controle de 1.600 e piloto de canal adiado). Usem os do motor que estiver na `main`.

## 2 · O threshold: o que o grupo defendia e o que ficou

| Data | O que o grupo defendia | Por que mudou |
|---|---|---|
| 24/11 (clínica, frase do grupo) | "Para os **Adormecidos com renovação ligada**, acreditamos que **precisão** pesa mais, porque um falso positivo acorda quem paga o anual sem usar (sleeping dog) e transforma receita garantida em cancelamento; já no Recém-chegado o erro caro é o oposto (recall)." O threshold era o ponto de equilíbrio de cada oferta: precisão mínima = custo ÷ (LTV de R$ 287 × reversão de 20%), ou cerca de 9% para push e e-mail e cerca de 96% para mês grátis com CS. "O threshold não é do modelo, é da oferta." | Ainda sem modelo: a reversão de 20% e os custos eram premissas |
| 26/11 (aula do César) | *A completar pelo grupo: o que ficou da calibração em aula.* | |
| 12/12, 1ª versão do PR #5 | 0,40, primeiro ponto acima do equilíbrio p* = 30 ÷ (0,20 × 415) = 0,36 | Escolhido no próprio teste, com horizonte de 92 dias. As revisões pediram 60 dias, separação no tempo e limiar escolhido na validação (Anexo A, decisão 5) |
| 12/12, 2ª versão | Por plano, escolhido na validação pelo maior valor: anual 0,40, mensal 0,70 | A reversão de 20% ainda era premissa; a campanha de agosto já tinha sido medida (PR #7) |
| 12/12, 3ª versão | Mensal 0,50, com a reversão medida de 39%; anual sem oferta paga | A Beatriz mostrou que quem já desligou a renovação saiu todo, com ou sem cupom (Anexo A, decisão 6) |
| 12/12, versão final (`a0fa422`) e 13/12 (PR #11) | **Sem threshold para a ação:** todo mensal com a renovação ligada recebe o desafio. **Limiar 0,179 para a oferta paga:** o terço de maior score, porque o orçamento não cobre o cupom para todos | O efeito está em quem ainda não avisou, e o desafio custa só o contato (R$ 0,01). O motivo do terço alto passou a ser o orçamento na revisão da Beatriz |

**O que sobreviveu da frase de 24/11.** "O threshold é da oferta" continua valendo: a ação barata (desafio) vai para todos os elegíveis,
o que maximiza o recall, e a ação cara (cupom) fica restrita ao terço alto. O cuidado com os sleeping dogs também: os Adormecidos são
quase todos anuais (só 43 elegíveis a ação em 30/09), e o anual fica sem oferta paga.

## 3 · Onde o modelo e a política erram (teste de julho)

As 1.469 saídas do teste, pelo que a política faz com cada grupo (§11 · [19]; `erros_politica_teste`):

| Grupo | Assinantes | Saídas | % das saídas | O que a política faz |
|---|---:|---:|---:|---|
| Mensal · renovação ligada · terço alto | 1.837 | 340 | 23% | desafio, ou cupom se o resgate for baixo |
| Mensal · renovação ligada · outros dois terços | 3.674 | 272 | 19% | só desafio (score abaixo do limiar) |
| Mensal · renovação desligada | 235 | 232 | 16% | nada: a campanha não teve efeito nesse grupo |
| Anual · renovação desligada | 2.109 | 526 | 36% | nada: efeito no anual inconclusivo |
| Anual · renovação ligada | 6.177 | 99 | 7% | nada: efeito no anual inconclusivo |

**Leitura**
- **A política alcança 42% das saídas** (os mensais com a renovação ligada). As outras 58% são de quem já avisou (mensais e anuais com
  a renovação desligada) ou de anuais com efeito não medido.
- **O maior grupo sem ação é o anual com a renovação desligada (36% das saídas).** O score acerta quase todos, mas a campanha não deu
  um efeito que justifique oferta paga. O teste do anual no motor (548 anuais com score ≥ 0,40, metade com plano de treino) é o que vai medir isso.
- **Falsos positivos da oferta paga:** 1.497 dos 1.837 do terço alto ficariam de qualquer jeito. Com cupom, é o custo de oferta para
  quem não precisava; por isso o desafio é o padrão.
- **Falsos negativos do terço alto:** 272 saídas ficaram abaixo do limiar e recebem só o desafio. No grupo difícil (quem ainda não
  avisou), a AUC cai para 0,677: o modelo antecipa pouco quem sai sem desligar a renovação (§5 · [8]).

**Limites** (detalhe na §14 do notebook e no [ADR 0007](adr/0007-modelo-de-saida.md))
- Coortes só de 2026: o desempenho pode mudar com a sazonalidade e com o preço.
- O score superestima a saída quando ela cai (0,144 contra 0,105 no teste). A calibração de Platt corrige a média (§5 · [10],
  `modelo_calibracao_lift.png`; `calibracao_teste`), mas a política só usa o score para ordenar.
- Os efeitos vêm de uma campanha por push e e-mail, com menos de 60 dias de janela. No WhatsApp ou no CS o efeito pode ser outro.
- O resgate do cupom é desconhecido.
- A importância por permutação (§8 · [13], `modelo_importancia.png`) não é causa. As duas variáveis mais importantes são de contrato
  (`dias_ate_renovacao` e `renovacao_desligada`).
- O score de 30/09 é uma previsão para até 29/11, ainda não observada.

## 4 · Evolução do modelo depois das revisões

Não está repetida aqui. Está em três lugares:
- **Notebook 04, §14**, tabela "O que mudou depois da revisão do PR #5": cada pedido de revisão, quem pediu e como ficou;
- **[Anexo A](anexos/anexo_a_diario_decisoes.md)**, decisões 5 (60 dias e separação no tempo) e 6 (oferta paga só com a renovação ligada);
- **[Anexo B](anexos/anexo_b_registro_ia.md)**, usos L1 a L9: o que a IA propôs e o que o grupo manteve, mudou ou descartou.
