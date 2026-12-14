# Business Case — Plano de Inteligência de Retenção

## 1. Recomendação executiva

Não recomendamos a liberação integral dos R$ 600 mil neste momento. Propomos validar uma implantação preditiva enxuta, condicionando a expansão à comprovação do uplift, dos custos reais e da viabilidade econômica.

A recomendação é uma proposta para deliberação do grupo e do Conselho. A superioridade financeira do Caminho B sobre o A ainda não foi demonstrada.

## 2. Resultados históricos V2 em 12 meses

| Implantação enxuta | Conservador | Base | Otimista |
|---|---:|---:|---:|
| Resultado líquido | -R$ 25.794 | R$ 4.638 | R$ 14.193 |
| ROI | -76,4% | 13,7% | 34,4% |
| VPL | -R$ 25.397 | R$ 1.980 | R$ 10.375 |
| Payback | Não atingido | 12 meses | 10 meses |

A implantação integral apresenta ROI negativo nos três cenários. No cenário base, o resultado em 12 meses é negativo em R$ 754.362.

O custo fixo mensal máximo para equilíbrio nominal da implantação enxuta é de R$ 1.386,47, condicionado às demais premissas.

## 3. Premissas e fontes

### Correção da base oficial — 14/12/2026

O enunciado original estabelece 14.753 pagantes em
30/09/2026, churn médio de 6,6% em 2026 e CAC de R$ 118.
A base de 27.901 do roteiro V2 foi desconsiderada após
o esclarecimento do Inteli.

O churn de 12,66% utilizado na projeção financeira
refere-se especificamente ao plano mensal.

Os R$ 600 mil permanecem como premissa do exercício
de Conselho, sujeita à confirmação do professor.


| Premissa | Valor | Fonte e justificativa |
|---|---:|---|
| Base tecnológica | 14.753 | Lote de scores de 30/09 |
| Base executiva | 14.753 | Enunciado original, p. 3; corte 30/09/2026 |
| Margem mensal | R$ 31,22 | saidas/uplift/ltv_por_plano.csv |
| Churn mensal | 12,66% | Mesmo arquivo; estimativa histórica do plano mensal |
| Uplift | Por cenário | saidas/decisao/cenarios.csv |
| Piloto de canais | R$ 5.982 | Motor de decisão; considerado uma única vez |
| Infraestrutura integral | R$ 18 mil/mês | Roteiro do professor |
| Engenheiro | R$ 240 mil/ano | Roteiro do professor |
| Investimento inicial integral | R$ 330 mil | Hipótese de simulação, sem orçamento detalhado validado |
| Investimento inicial enxuto | R$ 15 mil | Hipótese de integração incremental e reaproveitamento de recursos |
| Custo fixo enxuto | R$ 1 mil/mês | Hipótese de custo marginal, não cotação |
| Transferência do uplift | 50%, 75%, 100% | Sensibilidade de validade externa |
| Reposição de elegíveis | 25% por onda | Hipótese prudencial para evitar presumir renovação integral da população |
| Taxa de desconto | 15% ao ano | Hipótese analítica, não WACC validado |
| Teto CRM | R$ 40 mil/mês | Política proposta no motor de decisão |
| Verba do Conselho | R$ 600 mil | Case v2 |

Os R$ 330 mil representam um envelope hipotético para implantação, integração e engenharia inicial, não um orçamento contratado. A hipótese deve ser substituída por uma estimativa bottom-up antes da aprovação.

Os custos enxutos representam limites de uma implementação incremental com recursos existentes. Não pressupõem que a infraestrutura ou a equipe sejam gratuitas.

A reposição de 25% não é uma taxa observada. Deve ser validada em cortes sucessivos, considerando novos elegíveis, histórico de contatos e deduplicação por assinante. A V1 testa também reposição de 0% e 100%.

## 4. Governança financeira

O teto mensal de CRM e o investimento solicitado ao Conselho são restrições distintas.

O primeiro limita a reserva das intervenções em cada onda. O segundo limita o financiamento autorizado para implantação e expansão.

A V2 calcula custos econômicos totais, mas não constitui autorização de desembolso. Despesas futuras exigem nova aprovação quando ultrapassarem a verba disponível.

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

## 6. Playbook histórico de intervenção

| Persona | Base | Desafios | Teste anual | Hipótese de causa | Comunicação e teste |
|---|---:|---:|---:|---|---|
| Ao ar livre | 4358 | 1837 | 6 | Perda de relevância | Desafios externos; frequência semanal |
| Em casa | 3808 | 1673 | 8 | Monotonia | Variedade de treinos; recorrência |
| Recém-chegados | 3037 | 1614 | 0 | Falha de ativação | Formação de hábito; ativação em 7 dias |
| Esporádicos | 1785 | 336 | 115 | Inconsistência | Metas flexíveis; regularidade |
| Adormecidos | 1765 | 36 | 145 | Abandono do hábito | Retomada gradual quando elegível |

Fonte: saidas/decisao/base_por_segmento.csv.

Os drivers são hipóteses, não efeitos causais demonstrados por persona. A personalização não pode alterar a ação ou oferta autorizada pelo motor.

Na política anterior, preservar os 611 controles mensais e 274 controles anuais sem contato. O limiar 0,179 determina elegibilidade para ofertas pagas, não para todas as intervenções.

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

## 8. Cenários e sensibilidade

A V1 preserva 12 projeções e 81 combinações de sensibilidade.

A V2 acrescenta 24 projeções, com implantação integral e enxuta, leitura dos CSVs oficiais e separação de retenções previstas e maturadas.

A V3 acrescenta três cenários isolando a reversão incremental do desafio: 1,26%, 4,05% e 6,84%.

A última taxa é uma hipótese simétrica de sensibilidade, não um resultado experimental adicional. As demais premissas permanecem constantes.

## 9. Reprodutibilidade

Executar na raiz do repositório:

    python src/business_case.py
    python src/business_case_v2.py
    python -m src.business_case_v3
    python -m unittest discover -s tests -p 'test_business_case*.py' -v

Os testes verificam o comportamento computacional. Não comprovam a validade econômica das hipóteses.

## 10. Política revisada — V4

A V4 é a proposta recomendada para validação.
As versões anteriores são mantidas como histórico.

- 1.600 controles mensais e 4.507 tratados.
- 274 controles anuais e 274 testes anuais.
- Desafio como ação mensal; nenhum cupom.
- Piloto de canais adiado.
- Reserva inicial de CRM: R$ 286,86.
- Investimento inicial hipotético: R$ 15 mil.
- Custo fixo hipotético: R$ 1 mil/mês.

| Cenário | Prazo | Resultado | ROI | VPL |
|---|---:|---:|---:|---:|
| conservador | 6 meses | R$ -20,028.70 | -93.8% | R$ -19,862.03 |
| conservador | 12 meses | R$ -18,641.54 | -67.6% | R$ -18,622.70 |
| conservador | 24 meses | R$ -15,492.59 | -38.7% | R$ -16,087.63 |
| conservador | 36 meses | R$ -12,201.80 | -23.3% | R$ -13,781.91 |
| base | 6 meses | R$ -17,083.97 | -80.0% | R$ -17,116.06 |
| base | 12 meses | R$ 1,136.87 | 4.1% | R$ -811.92 |
| base | 24 meses | R$ 38,782.70 | 96.9% | R$ 29,539.04 |
| base | 36 meses | R$ 76,884.46 | 146.6% | R$ 56,256.84 |
| otimista | 6 meses | R$ -14,139.24 | -66.2% | R$ -14,370.09 |
| otimista | 12 meses | R$ 20,915.28 | 75.9% | R$ 16,998.87 |
| otimista | 24 meses | R$ 93,057.98 | 232.6% | R$ 75,165.72 |
| otimista | 36 meses | R$ 165,970.72 | 316.5% | R$ 126,295.59 |

O cenário base tem VPL negativo em 12 meses.
Não autorizar expansão integral sem validação.
O desenho realizado tem braços desiguais.
Reavaliar poder estatístico, custos reais e uplift.
O efeito otimista é hipótese, não evidência.
A V4 ainda não substitui a política do app.

Fonte: saidas/business_case/cenarios_v4.csv.
Planilha: docs/Vitaliza_ROI_V4.xlsx.

Reprodução: python -m src.business_case_v4

## 11. Consolidação V4

A V4 é a política proposta para validação.
As alocações anteriores são históricas.

| Persona | Base | Churn 90d | ARPU líquido | Desafio | Teste anual |
|---|---:|---:|---:|---:|---:|
| Ao ar livre | 4358 | 13.26% | R$ 28.20 | 1514 | 7 |
| Em casa | 3808 | 10.40% | R$ 28.52 | 1341 | 8 |
| Esporádicos | 1785 | 23.47% | R$ 24.69 | 303 | 98 |
| Adormecidos | 1765 | 27.94% | R$ 22.03 | 33 | 161 |
| Recém-chegados | 3037 | 18.80% | R$ 29.97 | 1316 | 0 |

ARPU líquido é proxy de valor, não LTV individual.
Churn histórico de perfis equivalentes em 30/06.

### Validação causal
Poder estatístico aproximado: 93.5%.
1.600 controles e 4.507 tratados mensais.
Efeito esperado: 3,0375 pontos percentuais.
Avaliação ITT após 60 dias.
Não garante detecção do efeito conservador.

### Riscos e contingências

| Risco | Impacto | Contingência |
|---|---|---|
| Uplift conservador | -R$ 18.642 em 12 meses | Não expandir |
| Custo fixo +R$ 500/mês | -R$ 6 mil/ano | Reduzir custo |
| Estrutura integral | Perda superior a R$ 750 mil na V2 | Implantação faseada |
| Contaminação do controle | Invalida inferência causal | Bloquear contatos |

### Auditoria
12 projeções reconciliadas com os fluxos mensais.
Tolerância inferior a R$ 0,01.
A planilha Excel requer conferência após recálculo.
Integração com app e API real ainda requer validação.
