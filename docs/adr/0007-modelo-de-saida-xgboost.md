# ADR 0007 · Modelo de saída XGBoost na coorte de junho, com threshold por custo

- **Status:** Proposto (em revisão no PR #5)
- **Data:** 12/12/2026
- **Responsáveis:** Luisa; revisores pedidos: Vitor, Beatriz e Milena
- **Componente:** Notebook 04 · `saidas/modelo/`

## Contexto

O Slide 4 do deck precisa de um score de saída por cliente, de um threshold justificado, de precisão e recall e de três clientes reais.
A segmentação ([ADR 0005](0005-segmentacao-regra-e-kmeans.md)) descreve o risco médio de cada grupo, mas não ordena os clientes dentro dele.
O desafio é não vazar informação do futuro e não confundir "já avisou que vai sair" com "vai sair".

## Decisão

- **Desenho:** treino e teste na coorte de 30/06/2026 (14.059 ativos; resposta = saída em jul–set), com variáveis só até 30/06.
  O modelo é aplicado aos 14.753 ativos de 30/09 para estimar a saída em out–dez.
- **Modelo:** XGBoost conservador (profundidade 4, taxa 0,03, early stopping), com todas as features do [ADR 0004](0004-features-por-data-de-corte.md), em separação 70/30 estratificada.
- **Referências obrigatórias:** a regra "renovação desligada → sai" e uma regressão logística.
- **Medida honesta:** além da AUC geral, a AUC no **grupo difícil** (mensais e anuais que renovam no trimestre, com a renovação ligada), porque o anual só sai na renovação e quem desligou já avisou.
- **Threshold por custo:** p* = custo ÷ (reversão × LTV) = 30 ÷ (0,20 × 415) = 0,36. Escolhido 0,40, o primeiro ponto da grade acima de p*, priorizando precisão.

## Alternativas consideradas

- **Regressão logística:** AUC 0,798 contra 0,903 do XGBoost. Não captura as interações do contrato (plano × data de renovação × renovação desligada).
- **Só a regra da renovação desligada:** AUC 0,651; não ordena quem ainda não avisou.
- **Treinar e avaliar em setembro:** impossível sem vazamento; a saída de out–dez ainda não foi observada.
- **Thresholds 0,30 ou 0,50:** valor líquido quase igual. 0,30 traz 13 saídas a mais e 29 alarmes falsos; 0,50 perde recall.
- **Outros algoritmos (random forest, LightGBM):** não testados; a comparação se limita às duas referências.

## Consequências

- AUC 0,903 no teste (validação cruzada 0,898 ± 0,005), mas **0,658 no grupo difícil**. Sem as variáveis de contrato, 0,769.
  O modelo reconhece bem quem já avisou e antecipa pouco quem não avisou: 90% dos Esporádicos e Adormecidos acima do corte em 30/09 já tinham desligado a renovação.
- 1.270 ativos acima do corte em 30/09 (832 Esporádicos e Adormecidos), dentro do teto de 300 contatos de CS e 1.500 de WhatsApp por mês.
- Custo por ação (R$ 30) e reversão (20%) são premissas até a análise da campanha de agosto; o threshold muda se elas mudarem.
- Uma só coorte, sem validação em outro período. O score não sabe a data de renovação de cada anual.
- O notebook copia funções do 03 ([ADR 0002](0002-notebooks-e-src.md)) e confere os segmentos com um `assert`.
- `resumo_modelo.json` é a interface proposta para o app GenAI da Tecnologia ([C4, nível 1](../arquitetura/c4.md#nível-1--contexto)).

## Fontes

PR #5; `notebooks/04_modelo_saida.ipynb`; `saidas/modelo/resumo_modelo.json`; `decisoes.md` (linhas de 12/12/2026 no PR #5).
