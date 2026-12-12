# Campanha de agosto — análise incremental
Execute `python src/uplift_agosto.py` na raiz do repositório. Resultados agregados em `saidas/uplift/`.
ITT: todos os sorteados, independentemente de abertura ou clique. Desfecho: fim de assinatura de 10/08 a 30/09 inclusive; janela observável de 52 datas, não 60 dias. IC95% normal aproximado, sem ajuste de multiplicidade. Plano atual usado como proxy do plano no sorteio; confirmar via eventos antes de decisão segmentada. Não há comprovação de resgate do cupom: custo máximo assume concessão a todos os sorteados, mais email de R$0,01. Push sem custo direto. LTV de margem ilustrativo usa receita oficial / ativos menos R$4,20, dividido por churn mensal de 6,6%; não é LTV causal nem previsão de duração incremental. Sensibilidade com R$100 e R$200. Não extrapolar efeitos de push/email para WhatsApp/CS sem teste. Não é motor individual nem ROI final; faltam segmentação pré-campanha, validação de heterogeneidade, custo real de resgate e IA, e teste prospectivo.

## Evolução da análise

- Segmentação histórica com corte em 09/08/2026.
- Reconstrução do plano contratual na data da campanha.
- Análise dos anuais elegíveis à renovação.
- Teste exato de Fisher e correção de Bonferroni.
- Sensibilidade à data inicial do desfecho.
- LTV de margem específico por plano.
- Sensibilidade financeira à taxa de resgate.

## Resultados

Dos 14.120 participantes, 14.072 possuem segmento
histórico e 1.225 são anuais elegíveis à renovação.

O cupom no plano mensal apresentou uplift de 5,64
pontos percentuais, significativo após Bonferroni.
As demais intervenções permanecem exploratórias.

## Limitações

A janela observada é inferior a 60 dias.
O LTV é uma aproximação financeira, não causal.
A taxa real de resgate permanece desconhecida.
Os custos de IA e operação ainda não estão incorporados.
O KMeans apresentou avisos numéricos, embora as
verificações de finitude e segmentação tenham passado.
A estabilidade dos clusters requer validação adicional.
Os intervalos de confiança são aproximações normais.

## Reprodução da análise revisada

Com as bases brutas disponíveis e os notebooks
01, 02 e 03 executados, rodar na raiz do projeto:

python src/segmentacao_historica.py
python src/uplift_segmentado.py
python src/uplift_financeiro.py

O LTV utiliza a receita líquida no corte de
09/08/2026 e o churn ponderado de abril a julho
de 2026, separadamente por plano.
