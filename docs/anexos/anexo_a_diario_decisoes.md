# Anexo A · Diário de decisões

Grupo 13 · Case Vitaliza · Data de corte da análise: 30/09/2026

Oito decisões que mudaram o resultado do trabalho, em ordem de data. Cada uma traz as alternativas, quem defendeu cada uma, a evidência que decidiu e onde conferir.
Quando o registro não diz quem defendeu uma alternativa, a entrada diz isso, em vez de supor.
As decisões de limpeza linha a linha estão no [`decisoes.md`](../../decisoes.md); as de método, nos [ADRs](../adr/README.md).

Decisões que mudaram:
- a **1** mudou depois da devolutiva da entrega parcial;
- a **6** inverteu a proposta que o grupo levou à clínica de orientação de 24/11, depois que a campanha de agosto foi separada pela situação da renovação;
- a **7** é uma afirmação do grupo corrigida na revisão;
- a **8** mudou duas vezes depois da primeira versão: o controle cresceu e o piloto de canais foi adiado (#15), e o custo de IA passou a ser medido (#18).

**Decisão confirmada em aula.** O roteiro do deck usava uma base de cerca de 28 mil assinantes (churn de 10,2%, LTV de R$ 287). O grupo decidiu em 08/12 usar os próprios números, calculados a partir do data room: 14.753 pagantes em 30/09/2026 e churn de 6,6% ao mês em 2026. Em aula (registro compartilhado com o grupo em 14/12), o Estúdio Inteli reconheceu que os cerca de 28 mil vinham de um filtro errado, confirmou a base oficial de 14.753 e disse que ajustaria os dados à base dos grupos. Uma revisão feita com IA ainda tratava os 27.901 como "case v2" e foi corrigida (Anexo B, B12).

## Resumo

| # | Data | Decisão | Mudou depois de |
|---|---|---|---|
| 1 | 07/11 → 10/12/2026 | Medir o uso só no período pago | Devolutiva da entrega parcial |
| 2 | 10/12/2026 | Segmentar em duas etapas: Recém-chegados por regra e k-means com k = 4 | Consequência da decisão 1 |
| 3 | 12/12/2026 | Receita oficial pelo contrato vigente, com conferência independente | Revisão do PR #3 |
| 4 | 12/12/2026 | Uso do app só com meses completos até o corte | Revisão do PR #7 |
| 5 | 12/12/2026 | Modelo de saída em 60 dias, com separação no tempo | Revisões do PR #5 |
| 6 | 24/11 → 12/12/2026 | Oferta paga só para mensais com a renovação ligada | Clínica de 24/11 e revisão do PR #5 |
| 7 | 12/12/2026 | Efeito da campanha no anual: inconclusivo, não zero | Revisão do PR #7 |
| 8 | 13 → 16/12/2026 | Motor de decisão único para o lote e para o app; controle de 1.600 e piloto de canais adiado | Revisões dos PRs #10, #12 e #14 |

---

## 1 · Medir o uso só no período pago (07/11 → 10/12/2026)

**Mudou depois da devolutiva da entrega parcial.**

- **Decisão anterior (07/11):** treinos por semana e aberturas do app divididos pela janela inteira de 90 dias, para todos.
- **Problema:** quem tinha acabado de assinar parecia usar pouco. Os Recém-chegados apareciam com 0,78 treino por semana. A devolutiva da entrega parcial apontou o problema.
- **Alternativas:**
  - manter a janela inteira, como na entrega parcial;
  - dividir pelo tempo "desde que assinou", incluindo o teste grátis;
  - medir só no período pago, de `inicio_pago` ao corte.
- **Quem defendeu:** a janela inteira foi a escolha da entrega parcial (Beatriz, com plano feito com o Claude). A taxa "desde que assinou" foi testada e descartada. A medida no período pago foi a correção adotada por Beatriz em 10/12.
- **Evidência que decidiu:** a taxa "desde que assinou" inflava os novos (2,9 treinos por semana), porque contava o teste grátis. No período pago, os Recém-chegados passam de 0,78 para 1,93 treino por semana e de 2,7 para 5,0 aberturas por mês (medianas). Afeta 2.963 dos 14.753 ativos, que têm menos de 90 dias pagos.
- **Fontes:** `decisoes.md` (linha de 10/12/2026, `src/features.py`); [ADR 0004](../adr/0004-features-por-data-de-corte.md); commit `0fbeaf6`.

## 2 · Segmentação em duas etapas: regra e k-means com k = 4 (10/12/2026)

- **Problema:** com as medidas corrigidas (decisão 1), o k-means da entrega parcial, que usava tempo de casa e índice social, ficou instável. Sem o índice social, só 67,7% dos assinantes ficavam no mesmo segmento; sem quem não treinou, 60,5%. O grupo dos novos se sustentava só em medidas que crescem com o tempo.
- **Alternativas:**
  - manter o k-means único da entrega parcial;
  - opção "B": k-means com k = 4 em todos, só com comportamento;
  - opção híbrida: Recém-chegados (menos de 3 meses) por regra e k-means com k = 4 nos demais, com 5 variáveis de comportamento;
  - k = 3 ou k ≥ 5.
- **Quem defendeu:** o grupo escolheu entre as opções B e híbrida em 10/12. O registro não diz quem defendeu cada uma. A execução foi de Beatriz, com o Claude, e a revisão no PR #1 foi do Vitor.
- **Evidência que decidiu:** na híbrida, a silhueta sobe de 0,23 para 0,35, o cotovelo fica em k = 4 e o ARI é ≥ 0,98 entre sementes e amostras. A sensibilidade mantém de 94% a 97% dos assinantes no mesmo segmento. Surge um grupo novo e acionável, os Esporádicos.
- **Resultado em 30/09:** Ao ar livre 4.358, Em casa 3.808, Esporádicos 1.785, Adormecidos 1.765 e Recém-chegados 3.037.
- **Fontes:** `decisoes.md` (linha de 10/12/2026, notebook 03); [ADR 0005](../adr/0005-segmentacao-regra-e-kmeans.md); PR #1.

## 3 · Receita oficial pelo contrato vigente, com conferência independente (12/12/2026)

- **Problema:** dois cálculos da receita líquida mensal equivalente em 30/09 davam valores diferentes.
- **Alternativas:**
  - R$ 405.500,81 em 14.753 contas, pelo contrato vigente (`src/receita.py`, PR #2, Vitor);
  - R$ 404.391,23 em 14.719 contas, pelo último pagamento aprovado (`src/receita_conferencia.py`, PR #3, Milena).
- **Quem defendeu:** Vitor fez o primeiro cálculo. Milena propôs a conferência independente e, de início, deixou a escolha condicionada à conciliação. Beatriz pediu, na revisão do PR #3, uma comparação conta a conta e escreveu o `src/comparar_receitas.py`.
- **Evidência que decidiu:** nas 14.719 contas comuns, os valores são idênticos. A diferença de R$ 1.109,59 por mês (0,27%) vem de 32 contas com ciclo vencido e cobrança recusada e de 2 com estorno pendente. O grupo adotou R$ 405.500,81, com a nota "inclui 32 assinantes em nova tentativa de cobrança".
- **Fontes:** `decisoes.md` (linha de 12/12/2026, receita); [ADR 0006](../adr/0006-receita-oficial-e-conferencia.md); PRs #2 e #3; `saidas/financeiro/`.

## 4 · Uso do app só com meses completos até o corte (12/12/2026)

- **Problema:** para medir a campanha de agosto, a segmentação foi refeita em 09/08, um corte no meio do mês. O arquivo `uso_mensal.csv` é mensal, então `montar_features("2026-08-09")` somava o mês de agosto inteiro, incluindo aberturas posteriores ao corte. Isso é um vazamento de informação do futuro.
- **Alternativas:**
  - tirar a variável de aberturas da segmentação de 09/08 e agrupar com 4 variáveis (solução inicial do PR #7);
  - corrigir `src/features.py` para usar só meses completos até o corte e voltar às 5 variáveis.
- **Quem defendeu:** a retirada da variável foi a solução do PR #7 (Milena). O Vitor apontou que os grupos de 09/08 não batiam com os de 30/09 (1.112 Esporádicos contra 1.785). Beatriz identificou o vazamento como a causa e corrigiu o `features.py` no PR #8, revisado pela Milena.
- **Evidência que decidiu:** a correção não muda nenhum valor em cortes de fim de mês: as features de 30/06 e 30/09 ficam idênticas. Em 09/08, mudam 12.261 de 14.074 valores, e 294 ficam vazios, todos de quem tinha menos de um mês de casa. Três testes sintéticos cobrem o caso (`tests/test_features.py`).
- **Fontes:** `decisoes.md` (linha de 12/12/2026, `uso_mensal.csv`); PRs #7 e #8; [ADR 0004](../adr/0004-features-por-data-de-corte.md).

## 5 · Modelo de saída em 60 dias, com separação no tempo (12/12/2026)

- **Problema:** a primeira versão do notebook 04 previa a saída em 92 dias (jul–set) e sorteava treino e teste 70/30 dentro da mesma coorte de 30/06. O enunciado pede a chance de sair "nos 60 dias seguintes ao corte" e uma avaliação "com separação no tempo".
- **Alternativas:**
  - manter a primeira versão (Luisa): 92 dias, sorteio 70/30 e limiar de 0,40 escolhido no próprio conjunto de teste;
  - 60 dias, com coortes de fim de mês separadas no tempo (treino em 31/01, 28/02 e 31/03, validação em 31/05 e teste em 31/07) e limiar escolhido na validação, sem tocar no teste.
- **Quem defendeu:** Luisa fez a primeira versão. Milena pediu primeiro o horizonte de 60 dias, a validação temporal, a comparação com árvore e Random Forest e o limiar escolhido na validação. Beatriz e Vitor conferiram esses pedidos no enunciado e concordaram. Luisa refez o notebook.
- **Evidência que decidiu:**
  - o texto do enunciado (objetivo 4);
  - no teste, o XGBoost teve AUC de 0,927, contra 0,919 na logística, 0,925 no Random Forest e 0,916 na árvore. No grupo difícil, de quem ainda não tinha avisado que ia sair, a AUC foi de 0,677;
  - o Vitor mostrou que o XGBoost parava em 374 árvores numa máquina e em 295 em outra. Por isso, o grupo fixou `n_jobs=1`, e duas execuções do zero passaram a dar o mesmo resultado.
- **Fontes:** `decisoes.md` (linha de 12/12/2026, desenho do modelo); [ADR 0007](../adr/0007-modelo-de-saida.md); PR #5.

## 6 · Oferta paga só para mensais com a renovação ligada (12/12/2026)

**Mudou depois de uma revisão sobre a campanha de agosto. A proposta levada à clínica de orientação de 24/11 era o oposto.**

- **Proposta inicial (24/11):** o rascunho da Luisa para a clínica de orientação com a Profa. Natália propunha desconto justamente para quem tinha desligado a renovação, e win-back para os Adormecidos nessa situação. *O rascunho não está no repositório; a fonte é a Luisa.*
- **Decisão anterior (12/12):** a segunda versão do modelo aplicava a todos os mensais a reversão média do cupom na campanha, de 39%. Esse número tinha sido sugerido por Beatriz na revisão do PR #7.
- **Problema:** separando o sorteio de agosto pela situação da renovação em 09/08, Beatriz encontrou dois grupos com comportamento oposto. Entre os mensais que já tinham desligado a renovação, 100% saíram no controle (48 pessoas) e 100% saíram com cupom (50). Entre os que estavam com a renovação ligada, o cupom reduziu a saída em 6,0 p.p. (de 11,7% para 5,7%) e o desafio em 4,1 p.p. A lista de maior score de 30/09 era quase toda de quem já tinha desligado a renovação.
- **Alternativas:**
  - manter 39% para todos os mensais;
  - usar o efeito por situação da renovação: zero para quem desligou e o efeito medido para quem não desligou.
- **Quem defendeu:**
  - o desconto para quem desligou a renovação foi a proposta da Luisa na clínica de 24/11;
  - a reversão média de 39% veio da revisão do PR #7 (Beatriz) e foi aplicada no PR #5 (Luisa);
  - a separação pela renovação foi proposta por Beatriz na revisão do PR #5. Luisa adotou a separação, e Milena e Vitor revisaram;
  - o terço de maior score (limiar 0,179) foi proposto pela Luisa no PR #5 (`a0fa422`), com o motivo "onde o efeito medido foi maior". Na revisão de Beatriz, o motivo principal passou a ser o orçamento, porque os intervalos dos três terços se sobrepõem (PR #11). Foi uma segunda mudança dentro da mesma decisão.
- **Evidência que decidiu:** a tabela por renovação, reproduzida em `saidas/modelo/efeitos_por_renovacao.csv`.
- **Regra adotada:**
  - elegível a ação: mensal com a renovação ligada (6.107 em 30/09);
  - elegível a oferta paga: também estar no terço de maior score (limiar 0,179; 2.036 pessoas), porque o orçamento não cobre o cupom para todos;
  - ficam sem oferta paga 168 mensais com a renovação desligada e 8.478 anuais.
- **Fontes:** `decisoes.md` (linha de 12/12/2026, política de intervenção); PRs #5 e #11; [ADR 0007](../adr/0007-modelo-de-saida.md).

## 7 · Efeito da campanha no anual: inconclusivo, não zero (12/12/2026)

**Uma afirmação do grupo corrigida na revisão.**

- **Afirmação inicial:** na revisão do PR #7, Beatriz escreveu que "no anual a reversão é zero" e sugeriu levar esse número ao modelo.
- **Alternativas:**
  - tratar o efeito no anual como zero;
  - tratar o efeito como inconclusivo, sem projeção financeira e sem oferta paga até haver medida.
- **Quem defendeu:** Beatriz defendeu o zero na primeira revisão. O Vitor mostrou que o dado não sustentava essa leitura, e Beatriz corrigiu publicamente a própria revisão. Milena ajustou o texto e o financeiro do PR #7.
- **Evidência que decidiu:** o anual só termina na renovação. Dos 8.341 anuais sorteados, só 1.225 renovavam entre 10/08 e 30/09; os outros 7.116 praticamente não tinham como sair (5 saídas, 0,1% no controle). Entre quem podia sair, os intervalos de confiança iam de cerca de −14 a +8 p.p., o que não distingue zero de um efeito grande em qualquer direção.
- **Consequência:** o anual ficou sem oferta paga. O motor criou um teste sorteado de oferta sem custo (plano de treino) para os 548 anuais com score ≥ 0,40, metade com contato e metade sem.
- **Fontes:** PR #7 (revisões do Vitor e comentário da Beatriz de 12/12/2026); `docs/metodologia.md` ("Campanha de agosto"); `decisoes.md` (teste do anual, 13/12/2026).

## 8 · Motor de decisão único para o lote e para o app (13 → 16/12/2026)

**Mudou duas vezes depois da primeira versão: controle e piloto (15/12) e custo de IA (16/12).**

- **Problema:** havia três regras de decisão diferentes: a do app (PR #9), a do motor da Milena (PR #10) e a política do notebook 04. O motor do #10 dava ação a todo mensal com score ≥ 0, inclusive a quem já tinha desligado a renovação, e não tinha grupo de controle nem os tetos de canal.
- **Alternativas:**
  - corrigir o #10 aos poucos;
  - reescrever o motor sobre o lote e o `politica.json` (PR #12, a partir do commit da Milena), mantendo o que o #10 trouxe:
    a escolha da ação de maior valor dentro do orçamento de R$ 40 mil (no #10, por otimização inteira),
    a reserva da oferta inteira no orçamento (o cupom conta R$ 35,91 mesmo que o resgate esperado seja menor)
    e os cenários conservadores;
  - deixar cada app com sua regra.
- **Quem defendeu:** a Milena criou o primeiro motor (#10), com otimização dentro do orçamento, reserva integral do cupom, nove testes e 36 cenários de sensibilidade (LTV, resgate e custo de IA) em dados sintéticos. Beatriz propôs assumir o motor a partir do #10, e o grupo aceitou. Na revisão do #12, o Vitor mostrou que a decisão individual podia recomendar um cupom que não cabia no saldo e pediu para identificar o braço de push/e-mail sorteado no piloto. A Luisa verificou que a decisão individual divergia da alocação em 885 casos: recomendaria contato para os 611 do controle mensal e deixaria de mostrar o plano de treino para os 274 do tratamento anual. A Luisa mostrou que os 300 contatos de CS custavam R$ 5.415 dos R$ 6.328 do cenário base, pediu o custo do piloto à parte e observou que uma amostra menor poderia bastar. Beatriz manteve os 300 e separou o custo.
- **Evidência que decidiu:**
  - com a nova função `recomendar`, o app e o lote concordam nos 14.753 assinantes (conferido pela Luisa), e ninguém do controle recebe contato;
  - o piloto de canal tem três braços com o mesmo score médio, de 0,20;
  - no cenário base, o piloto custa R$ 5.982. O valor líquido é de R$ 48.621 com o piloto e de R$ 54.603 sem ele;
  - o teste de CS foi mantido em 300 pessoas, como escolha do grupo, e a Luisa ressalvou que a leitura dele é exploratória.
- **O que mudou depois (15/12, PR #15):** na revisão do business case (#14), a Milena mostrou que o controle de 10% (611 mensais) não tinha poder para medir o efeito esperado: com 11,7% de saída no controle e queda de 3,04 p.p. (4,05 × 75% de transferência), o teste pede cerca de 1.550 por braço. A V4 do business case gravava uma segunda política, com 1.600 controles e sem piloto de canais; Beatriz pediu que a mudança fosse feita no próprio motor, para haver uma política só. O grupo aceitou o desenho da Milena:
  - controle de 1.600 elegíveis sorteados; poder de 92% no efeito esperado e de 17% no conservador;
  - piloto de WhatsApp e CS adiado (custava R$ 5.982 por onda, sem efeito medido nesses canais);
  - desafio como ação padrão, sem cupom no cenário base;
  - o business case passou a ler as saídas do motor e recomenda implantação enxuta e faseada, sem liberar os R$ 600 mil.
- **E depois (16/12, PR #18):** a premissa de R$ 0,05 por mensagem deu lugar a uma projeção pela tarifa paga, com câmbio de R$ 5,74 e tokens medidos em chamadas reais do app ao Gemini. O desafio consumiu 182 tokens de entrada e 32 de saída, o equivalente projetado a R$ 0,00054. O cupom consumiu 200 e 38 tokens, o equivalente a R$ 0,00061. Na versão do PR, a atualização reduziu o custo esperado do cenário base de R$ 287 para R$ 50 por onda. Vitor reproduziu as saídas do motor e aprovou a mudança antes da incorporação à `main`. [Revisão do PR #18](https://github.com/beatrizpeano/vitaliza-grupo-14/pull/18#pullrequestreview-6363116499)
- **Fontes:** `decisoes.md` (linhas de 13/12, 15/12 e 16/12/2026); PRs #10, #12, #14, #15 e #18; `docs/metodologia.md` ("Motor de decisão"); `saidas/decisao/`.


### Complemento da decisão 8 — Homologação de 17/12

- Política final (#21 e #22): 4.507 tratados mensais,
  1.600 controles, 7/8 anuais sem disparo real e 2.082 em exclusão prudencial.
- Business case (#14): ROI de 5,96% em 12 meses,
  payback de 12 meses e VPL de -R$ 367,95.
- Homologação: 104 testes aprovados e quatro
  notebooks executados.
- O retreinamento em Python 3.12, fora do ambiente oficial Python 3.10 (ADR 0010), apresentou
  diferenças nos scores. O grupo deve preservar
  o modelo oficial até esclarecer a divergência.
- A inferência oficial, o motor e o business case
  foram reproduzidos sem diferenças nos CSVs.
- Vitor conferiu no app os 14.753 perfis do lote regenerado e validou dois casos. O `CASO-00025` ficou em “não acordar”, sem contato ou rascunho. O `CASO-00737` exibiu plano de treino por push/e-mail no tratamento anual. A conferência foi feita em modo demonstração, sem disparo real. [Revisão do PR #17](https://github.com/beatrizpeano/vitaliza-grupo-14/pull/17#pullrequestreview-6401580112)
- A avaliação das extrações de IA depende dos
  arquivos locais de rotulagem e respostas Gemini.
- Evidências: PRs #14, #16, #19, #21 e comentário
  de homologação no PR #13.
