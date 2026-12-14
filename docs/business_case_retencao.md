# Business Case — Plano de Inteligência de Retenção

## Recomendação executiva

Priorizar o Caminho B, com investimento modular e
liberação de recursos condicionada à comprovação
do retorno incremental.

## Fundamentação

O modelo conecta as entregas dos PRs #3, #7, #10
e #12, integrando receita, uplift experimental,
LTV de margem e motor de decisão.

O retorno positivo das intervenções não implica
viabilidade do investimento integral de R$ 600 mil.

## Resultados em 12 meses

| Cenário | Margem incremental | Resultado líquido | ROI |
|---|---:|---:|---:|
| Conservador | R$ 7.031 | -R$ 793.032 | -99,1% |
| Base | R$ 38.389 | -R$ 761.674 | -95,2% |
| Otimista | R$ 56.840 | -R$ 750.701 | -93,0% |

Nenhum dos três cenários apresenta payback em
até 36 meses.

## Metodologia

- Reconhecimento mensal da margem incremental.
- Sobrevivência dos clientes retidos.
- Janela de maturação de 60 dias.
- Restrição de orçamento de CRM.
- Reserva integral das ofertas.
- VPL com taxa anual de 15%, premissa do grupo.
- Controle de repetição da população elegível.
- 81 combinações de sensibilidade.
- 11 testes automatizados aprovados.

## Plano de implementação

Semanas 1-2: qualidade e integração dos dados.
Semanas 3-4: piloto de intervenções.
Semanas 5-6: validação preditiva e econômica.
Semanas 7-8: integração com CRM e GenAI.
Semanas 9-10: avaliação operacional e decisão
sobre continuidade, respeitando a maturação
posterior dos resultados experimentais.

## Indicadores

Churn, uplift versus controle, LTV/CAC, custo por
retenção incremental, ROI, VPL, payback e custo
real de IA por intervenção.

## Limitações

Os custos fixos, renovação da população elegível,
transferibilidade do uplift e taxa de desconto
são premissas de simulação, não valores observados.

A continuidade após seis meses exige financiamento
adicional. Os resultados não representam uma
projeção validada para toda a empresa.

Os testes validam o comportamento computacional,
não a validade econômica das premissas.

## Reprodutibilidade

python src/business_case.py

python -m unittest discover -s tests -p test_business_case.py -v
