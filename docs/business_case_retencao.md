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

## V2 — Viabilidade econômica e implantação modular

A V2 consome diretamente os resultados oficiais do motor
de decisão e os indicadores de LTV por plano.

### Evoluções
- 24 projeções adicionais.
- Separação entre piloto e custos recorrentes.
- Cenários de implantação integral e enxuta.
- Retenções previstas e maturadas separadamente.
- Cálculo do ponto de equilíbrio.
- 20 testes financeiros aprovados.

### Cenário base em 12 meses

| Indicador | Integral | Enxuta |
|---|---:|---:|
| Investimento inicial | R$ 330.000 | R$ 15.000 |
| Custo fixo mensal | R$ 38.000 | R$ 1.000 |
| Resultado líquido | -R$ 754.362 | R$ 4.638 |
| ROI | -95,2% | 13,7% |

O custo fixo mensal máximo para equilíbrio nominal
no cenário enxuto é de R$ 1.386,47.

Os custos da implantação enxuta são hipóteses
condicionadas ao reaproveitamento da infraestrutura.

### Recomendação ao Conselho

Priorizar o caminho preditivo com liberação modular
do investimento, condicionada à comprovação do uplift,
dos custos reais e da margem incremental.

A comparação financeira completa com o Caminho A
depende da disponibilidade de seus custos.

### Reprodutibilidade

python src/business_case_v2.py

python -m unittest discover -s tests -p 'test_business_case*.py' -v
