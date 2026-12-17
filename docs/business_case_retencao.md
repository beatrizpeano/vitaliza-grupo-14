# Business Case — Plano de Inteligência de Retenção

## 1. Recomendação ao Conselho

Recomendamos uma implantação preditiva enxuta e faseada,
sem liberação integral dos R$ 600 mil.

O cenário base apresenta resultado nominal positivo em
12 meses, mas VPL negativo. A expansão depende da validação
causal do uplift, dos custos reais e da viabilidade econômica.

## 2. Resultados financeiros

| Cenário | Prazo | Resultado líquido | ROI | VPL |
|---|---:|---:|---:|---:|
| Conservador | 6 meses | R$ -19.729,58 | -93,69% | R$ -19.577,84 |
| Conservador | 12 meses | R$ -18.162,94 | -67,03% | R$ -18.178,74 |
| Conservador | 24 meses | R$ -14.655,05 | -37,42% | R$ -15.355,75 |
| Conservador | 36 meses | R$ -11.005,31 | -21,48% | R$ -12.799,67 |
| Base | 6 meses | R$ -16.784,85 | -79,70% | R$ -16.831,87 |
| Base | 12 meses | R$ 1.615,47 | 5,96% | R$ -367,95 |
| Base | 24 meses | R$ 39.620,24 | 101,16% | R$ 30.270,92 |
| Base | 36 meses | R$ 78.080,95 | 152,39% | R$ 57.239,08 |
| Otimista | 6 meses | R$ -13.840,12 | -65,72% | R$ -14.085,89 |
| Otimista | 12 meses | R$ 21.393,88 | 78,96% | R$ 17.442,83 |
| Otimista | 24 meses | R$ 93.895,52 | 239,73% | R$ 75.897,60 |
| Otimista | 36 meses | R$ 167.167,20 | 326,26% | R$ 127.277,84 |

No cenário base, o payback nominal ocorre no mês 12.
O custo fixo mensal máximo para equilíbrio nominal
é de aproximadamente R$ 1.134,62.

## 3. Premissas e fontes

| Premissa | Valor | Fonte |
|---|---:|---|
| Base ativa em 30/09/2026 | 14.753 | Enunciado, p. 3 |
| CAC | R$ 118 | Enunciado |
| Churn global médio | 6,6% | Enunciado |
| Margem mensal | R$ 31,22 | saidas/uplift/ltv_por_plano.csv |
| Churn do plano mensal | 12,66% | Mesmo arquivo |
| Investimento inicial | R$ 15 mil | Hipótese de implantação incremental |
| Custo fixo mensal | R$ 1 mil | Hipótese, não cotação |
| Transferência do uplift | 75% | Hipótese prudencial |
| Reposição de elegíveis | 25% por onda | Hipótese não observada |
| Taxa de desconto | 15% a.a. | Hipótese analítica |
| Teto CRM | R$ 40 mil/mês | Enunciado, seção 03 |
| Verba do Conselho | R$ 600 mil | Roteiro do professor; mantida como referência da decisão, por não contradizer o enunciado (orientação de 16/12) |
| Custo por onda completa | R$ 47,56 | Motor oficial (com o grupo "não acordar", PR #21) |
| Custo unitário de IA | R$ 0,00054 | Projeção paga: 182 tokens de entrada, 32 de saída e câmbio de R$ 5,74 (PR #18) |

Os custos de implantação exigem orçamento bottom-up.
A reposição deve ser validada em cortes sucessivos,
com deduplicação e histórico de contatos.

## 4. Política oficial e validação causal

- 6.107 mensais elegíveis.
- 4.507 tratados com desafio e 1.600 controles.
- 7 anuais no teste de plano de treino e 8 no controle, só entre anuais com a renovação ligada (14 dos 15 são Adormecidos): demonstração operacional, sem disparo real até haver protocolo do anual aprovado, e sem poder para medir efeito.
- 2.082 anuais com a renovação desligada no grupo "não acordar": exclusão prudencial, sem contato e sem custo (PRs #21 e #22). Na campanha de agosto, entre os anuais que renovavam na janela e já tinham desligado em 09/08, 96% saíram sem contato e 98% com contato: o contato não teve benefício demonstrado nessa amostra.
- Nenhum cupom no cenário operacional base.
- Piloto de canais adiado.
- Poder estatístico estimado: 91,89% no cenário central
  e 17,39% no conservador.
- Avaliação por intenção de tratar após 60 dias.

O desenho não garante detectar efeitos pequenos.
Ausência de significância não comprova ausência de efeito.

Os cenários financeiros variam somente a reversão:
1,26%, 4,05% e 6,84%. As taxas são arredondadas.
A última é uma hipótese de sensibilidade, não evidência.

O cenário otimista do motor, que inclui cupons,
não corresponde ao cenário otimista financeiro.

O CRM limita a reserva por onda; a verba do Conselho
limita o financiamento da implantação. São restrições distintas.

## 5. Comparação Caminho A versus B

| Dimensão | Caminho A | Caminho B |
|---|---|---|
| Estratégia | Win-back reativo | Engagement forecasting |
| Prazo do case | 4 semanas | 6 semanas de dados + 4 de modelo |
| Impacto financeiro em 26 semanas | A recalcular | A recalcular |
| Risco | Não alcança cerca de um terço dos cancelamentos | Contatos desnecessários e custo estrutural |
| Strava | Resposta predominantemente reativa | Capacidade de personalização antecipada |

As projeções originais da CFO não foram validadas para a base corrigida. O Caminho B exige 60% mais orçamento inicial, segundo o roteiro.

Sem os custos completos do Caminho A, não é possível comparar VPL ou ROI dos dois caminhos de forma conclusiva.


O enunciado registra 67% dos encerramentos de junho
a setembro nas lojas de aplicativos, o que limita
a cobertura de um fluxo reativo próprio.

## 6. Playbook por persona

| Persona | Base | Churn 90d | ARPU líquido | Desafio | Teste anual (tratados) | Hipótese de intervenção |
|---|---:|---:|---:|---:|---:|---|
| Ao ar livre | 4.358 | 13,26% | R$ 28,20 | 1.514 | 0 | Desafios externos |
| Em casa | 3.808 | 10,40% | R$ 28,52 | 1.341 | 0 | Variedade de treinos |
| Esporádicos | 1.785 | 23,47% | R$ 24,69 | 303 | 0 | Metas flexíveis |
| Adormecidos | 1.765 | 27,94% | R$ 22,03 | 33 | 7 | Retomada gradual |
| Recém-chegados | 3.037 | 18,80% | R$ 29,97 | 1.316 | 0 | Formação de hábito |

O teste anual segue o motor atual (`base_por_segmento.csv`, coluna `plano_treino`): 7 tratados, todos Adormecidos, e 8 no controle. É demonstração operacional, sem disparo real.

Fontes: saidas/segmentacao/perfil_segmentos.csv
e saidas/decisao/base_por_segmento.csv.

Churn histórico de perfis equivalentes em 30/06.
ARPU é proxy de valor, não LTV individual.
Os drivers são hipóteses, não efeitos causais por persona.
O limiar 0,179 determina elegibilidade para oferta paga,
não para toda intervenção. Preservar todos os controles.

## 7. Calendário e critérios de continuidade

- Semanas 1–2: auditoria de dados e orçamento.
- Semanas 3–4: preparação do piloto, elegibilidade e controles.
- Semanas 5–6: integração e validação técnica.
- Semanas 7–8: testes operacionais, CRM e GenAI.
- Semanas 9–10: avaliação operacional e decisão sobre lançamento.

A projeção financeira adota início no mês 4, com ondas bimestrais, como hipótese conservadora de implantação e maturação. Não representa o calendário mensal operacional do motor.

A avaliação causal deve ocorrer 60 dias após o início do piloto efetivo.

A expansão exige margem incremental conservadora positiva, custos medidos, VPL não negativo na escala validada e preservação dos controles.

KPIs: churn, uplift por intenção de tratar, intervalo de confiança, custo por retenção incremental, margem, ROI, VPL, payback e custo real de IA.


## 8. Riscos e contingências

| Risco | Impacto | Contingência |
|---|---|---|
| Uplift conservador | Perda de R$ 18.162,94 em 12 meses | Não expandir |
| Custo fixo adicional de R$ 500/mês | Redução de R$ 6 mil no resultado anual | Reduzir custo |
| Contaminação do controle | Compromete inferência causal | Bloquear contatos |
| Contato que antecipa a saída de quem paga sem usar ("sleeping dogs") | Exploratório: entre os Adormecidos anuais com a renovação ligada, a saída foi de 13,2% sem contato para 32,6% com contato (amostra pequena) | Manter os 2.082 que já desligaram a renovação fora dos disparos (já decidiram sair, a mensagem só custaria); medir o efeito nos Adormecidos anuais com a renovação ligada antes de ampliar o contato |
| Consumo de tokens superior à amostra medida | Pressão sobre margem | Medir tokens e revisar orçamento |

## 9. Reprodutibilidade e auditoria

Executar na raiz:

    python src/motor_decisao.py
    python src/business_case.py
    python -m unittest discover -s tests -v

Planilha: docs/Vitaliza_ROI.xlsx.

A versão anterior foi reconciliada em 60 indicadores. Os resultados atuais incorporam o custo atualizado do PR #18.
Os testes não comprovam a validade econômica das hipóteses.
A chamada real ao Gemini foi demonstrada no PR #9. A projeção paga não inclui infraestrutura, novas tentativas ou extrações adicionais.

O histórico das versões anteriores permanece no Git.
