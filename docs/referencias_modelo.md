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
| **Limiar da política (oferta paga), em 30/09** | **0,179**: início do terço de maior score entre os mensais com a renovação ligada em 30/09. Só vale para o lote de 30/09 | §12 · [20]; `politica.limiar.mensal` |
| **Precisão da oferta paga, no teste** | **18,5%** (340 dos 1.837 marcados saíram), no terço alto da própria coorte de julho: a regra que, em 30/09, dá o limiar de 0,179 | §11 · [19]; `metricas_politica_teste` |
| **Recall da oferta paga, no teste** | **56%** das saídas dos mensais com a renovação ligada; 40% de todas as saídas de mensais (mesmo terço alto de julho) | §11 · [19]; `metricas_politica_teste` |
| Precisão e recall da ação (todos os mensais com a renovação ligada) | 11,1% e 73% das saídas de mensais | §11 · [19]; `metricas_politica_teste` |
| Saída no terço alto contra o resto, no teste | 18,5% contra 7,4% | §11 · [16]; `politica_no_teste` |
| Referência: corte 0,50, mensais | precisão 81%, recall 31% | §11 · [16] e [19]; `corte_050_teste` |
| Matriz de confusão (corte 0,50 e terço alto) | gráfico | §11 · [17], `modelo_matriz_confusao.png` |
| Elegíveis em 30/09 | 6.107 mensais elegíveis a ação, dos quais 2.036 também a oferta paga | §12 · [20]; `elegiveis` |
| Tratados em 30/09 | dos 6.107 elegíveis, **4.507 recebem o desafio** e **1.600 ficam no controle sorteado**, sem contato | motor: `saidas/decisao/resumo_base.csv`, `cenarios.csv` |
| Cupons, só no cenário otimista (10% de resgate) | 1.112 cupons e 3.395 desafios dentro dos R$ 40 mil; nos cenários conservador e base, nenhum cupom | motor: `saidas/decisao/cenarios.csv` |
| Sem desafio nem oferta paga em 30/09 | 168 mensais com a renovação desligada e 8.478 anuais. Dos anuais, 2.082 já desligaram a renovação (grupo "não acordar"), 15 estão no teste do anual e 6.381 ficam sem ação | §12 · [20]; `aplicacao_30_09`; motor: `resumo_base.csv` |
| Clientes reais | cinco casos, na tabela abaixo | §13 · [21]; `caso_integrado`; lote do motor |

**Clientes reais, pelos códigos do app.** A decisão é a do lote do motor em 30/09, cenário base.

| Código | Perfil | Score | Decisão |
|---|---|---:|---|
| `CASO-00708` | Adormecidos, mensal, renovação ligada | 0,647 | desafio por push e e-mail; acima do limiar, é elegível à oferta paga |
| `CASO-02875` | Em casa, mensal, renovação ligada | 0,179 | desafio por push e e-mail; logo abaixo do limiar, não é elegível à oferta paga |
| `CASO-00001` | Ao ar livre, mensal, renovação desligada | 0,998 | sem contato: renovação já desligada |
| `CASO-00025` | Adormecidos, anual, renovação desligada | 0,993 | sem contato: grupo "não acordar" |
| `CASO-00737` | Adormecidos, anual, renovação ligada, renova em 56 dias | 0,474 | teste do anual, braço com plano de treino (demonstração do fluxo, sem disparo real) |

- **Arredondamento:** no `CASO-02875`, o score (0,17934169) e o limiar (0,17934172) aparecem como 0,179. A regra compara os valores
  antes de arredondar, e por isso ele fica abaixo.
- **Origem:** os quatro primeiros são os casos da §13 do notebook, que os mostra por `user_id`. O `CASO-00737` vem do lote do motor: é o
  de maior score no braço tratado do teste do anual com renovação nos 60 dias. A chave entre código e `user_id` fica em
  `dados/processados/`, fora do git. No deck, usem só o código.

**Por que a precisão da oferta paga é baixa (18,5%) e isso não é um problema.** A oferta paga não é escolhida pelo acerto do score:
ela vai para quem a campanha de agosto mostrou que muda de ideia (mensais com a renovação ligada), e o score só decide quem fica com
o cupom quando o orçamento não cobre todos. Os 81,5% marcados que não saíram na janela do teste são o custo dessa escolha. Isso não identifica quem ficaria sem nenhuma ação: a janela do teste inclui a campanha de agosto, e a precisão de um score não mede efeito causal individual. É por isso que o
desafio, sem custo de oferta, é a ação padrão com 25% de resgate, e o cupom só compensa se menos de 14% o usarem (§10 · [15];
`resgate_empate_cupom_desafio`).

### Slide 5 · Plano e métricas (efeitos usados no ROI)

| Número | Valor | Onde |
|---|---|---|
| Efeito do cupom, mensais com a renovação ligada | −6,0 p.p. (11,7% → 5,7%); limite inferior com Bonferroni 3,4 p.p. | §9 · [14]; `efeitos_campanha`; `saidas/modelo/efeitos_por_renovacao.csv` |
| Efeito do desafio, mesmo grupo | −4,1 p.p.; limite inferior 1,3 p.p. | §9 · [14]; `efeitos_campanha` |
| Mensais que já tinham desligado a renovação | 100% saíram no controle (48) e com cupom (50): nenhum efeito observado nesta amostra, o que não prova efeito nulo | §9 · [14]; `efeitos_campanha` |
| Anuais que já tinham desligado e renovavam na janela | 96,1% saíram sem contato (122/127) e 98,4% com contato (367/373), p = 0,16: sem benefício demonstrado | [metodologia](metodologia.md), motor de decisão, grupo "não acordar" |
| Efeito no terço alto de score | cupom −8,6 p.p.; desafio −6,0 p.p. | §9 · [14]; `efeitos_campanha` |
| Valor por contato e empate cupom × desafio | cupom só compensa com resgate abaixo de 14% | §10 · [15]; `valor_por_contato`, `resgate_empate_cupom_desafio` |
| LTV de margem | mensal R$ 246,62; anual R$ 620,94 | §10 · [15]; `politica.ltv` (fonte: `saidas/uplift/ltv_por_plano.csv`) |

Contatos, controle, custos, cupons e valor líquido de cada cenário são do motor de decisão (`src/motor_decisao.py`,
`saidas/decisao/cenarios.csv`), não do notebook 04. As contas da §12 do notebook supõem contato com todos os elegíveis, sem grupo de controle.

## 2 · O threshold: o que o grupo defendia e o que ficou

| Data | O que o grupo defendia | Por que mudou |
|---|---|---|
| 24/11 (clínica, frase do grupo) | "Para os **Adormecidos com renovação ligada**, acreditamos que **precisão** pesa mais, porque um falso positivo acorda quem paga o anual sem usar (sleeping dog) e transforma receita garantida em cancelamento; já no Recém-chegado o erro caro é o oposto (recall)." O threshold era o ponto de equilíbrio de cada oferta: precisão mínima = custo ÷ (LTV de R$ 287 × reversão de 20%), ou cerca de 9% para push e e-mail e cerca de 96% para mês grátis com CS. "O threshold não é do modelo, é da oferta." | Ainda sem modelo: a reversão de 20% e os custos eram premissas. O LTV de R$ 287 era o do roteiro; depois foi substituído pelo LTV de margem do grupo, **R$ 246,62** no mensal. Não usar o 287 no deck |
| 12/12, 1ª versão do PR #5 | 0,40, primeiro ponto acima do equilíbrio p* = 30 ÷ (0,20 × 415) = 0,36 | Escolhido no próprio teste, com horizonte de 92 dias. As revisões pediram 60 dias, separação no tempo e limiar escolhido na validação (Anexo A, decisão 5) |
| 12/12, 2ª versão | Por plano, escolhido na validação pelo maior valor: anual 0,40, mensal 0,70 | A reversão de 20% ainda era premissa; a campanha de agosto já tinha sido medida (PR #7) |
| 12/12, 3ª versão | Mensal 0,50, com a reversão medida de 39%; anual sem oferta paga | A Beatriz mostrou que quem já desligou a renovação saiu todo, com ou sem cupom (Anexo A, decisão 6) |
| 12/12, versão final (`a0fa422`) e 13/12 (PR #11) | **Sem threshold para a ação:** todo mensal com a renovação ligada é elegível ao desafio. **Limiar 0,179 para a oferta paga:** o terço de maior score, porque o orçamento não cobre o cupom para todos | O efeito está em quem ainda não avisou, e o desafio custa só o contato (R$ 0,01). O motivo do terço alto passou a ser o orçamento na revisão da Beatriz |
| 16/12 (PRs #15 e #21) | A regra e o limiar não mudam. Dos 6.107 elegíveis, 4.507 recebem o desafio e 1.600 ficam no controle sorteado; os 2.082 anuais com a renovação desligada ficam sem contato | Sem controle não dá para medir o efeito no piloto; nos anuais que já desligaram, a campanha não mostrou benefício do contato |

**O que sobreviveu da frase de 24/11.** "O threshold é da oferta" continua valendo: a ação barata (desafio) tem como elegíveis todos os
mensais com a renovação ligada, o que maximiza o recall, e a ação cara (cupom) fica restrita ao terço alto. O cuidado com os Adormecidos
de renovação ligada também: entre os anuais desse grupo que renovavam na janela da campanha, saíram 13,2% sem contato (5/38) e 32,6% com
contato (29/89). É um sinal exploratório, com amostra pequena e sem correção para múltiplos testes (p = 0,03), medido com conteúdo, desafio
e cupom, não com o plano de treino. O anual fica sem oferta paga.

## 3 · Onde o modelo e a política erram (teste de julho)

As 1.469 saídas do teste, pelo que a política prevê para cada grupo (§11 · [19]; `erros_politica_teste`):

| Grupo | Assinantes | Saídas | % das saídas | O que a política prevê |
|---|---:|---:|---:|---|
| Mensal · renovação ligada · terço alto | 1.837 | 340 | 23% | desafio, ou cupom se o resgate for baixo |
| Mensal · renovação ligada · outros dois terços | 3.674 | 272 | 19% | só desafio (fora do terço alto) |
| Mensal · renovação desligada | 235 | 232 | 16% | nada: na amostra da campanha, todos saíram, com ou sem cupom |
| Anual · renovação desligada | 2.109 | 526 | 36% | nada: grupo "não acordar", sem benefício demonstrado do contato |
| Anual · renovação ligada | 6.177 | 99 | 7% | nada, fora o teste do anual: efeito inconclusivo |

**Leitura**
- **A cobertura potencial da política é de 42% das saídas do teste de julho** (as dos mensais com a renovação ligada). Não é o alcance
  efetivo do piloto: em 30/09, 1.600 dos 6.107 elegíveis (26%) ficam no controle, e nem todo contato evita uma saída. As outras 58% são
  de quem já desligou a renovação (mensais e anuais) ou de anuais com efeito inconclusivo.
- **O maior grupo sem ação é o anual com a renovação desligada (36% das saídas).** A falta de benefício observado é um limite da
  evidência, não uma conclusão definitiva: a campanha usou conteúdo, desafio e cupom, por push e e-mail, numa amostra pequena de quem
  renovava na janela. Outra ação ou outro momento pode ter outro efeito.
- **O teste do anual** só inclui quem ainda não desligou a renovação e tem score ≥ 0,40: 15 em 30/09, 7 com plano de treino e 8 no
  controle. É demonstração do fluxo, sem poder para medir efeito e sem disparo real até haver um protocolo aprovado.
- **Falsos positivos da oferta paga:** 1.497 dos 1.837 do terço alto não saíram na janela do teste. Não dá para dizer quantos
  ficariam sem nenhuma ação, porque a janela inclui a campanha de agosto. Com cupom, cada um deles é custo de oferta a pessoas sem saída
  observada; por isso o desafio é o padrão.
- **Falsos negativos do terço alto:** 272 saídas ficaram fora do terço alto e só seriam elegíveis ao desafio. No grupo difícil (quem ainda não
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
