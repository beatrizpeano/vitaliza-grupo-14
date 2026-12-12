# Dicionário das variáveis por assinante

Implementação: [features.py](../src/features.py) e [notebook 02](../notebooks/02_eda.ipynb). Unidade: conta pagante ativa no corte, identificada por `user_id` (índice). As proporções são armazenadas entre 0 e 1. Janela padrão: 90 dias, incluindo o dia do corte; para treinos na janela, começa no maior entre início pago e início da janela.

| Variável | Fonte | Definição / tratamento |
|---|---|---|
| plano | assinaturas_periodos | Mensal ou anual |
| canal_cobranca | assinaturas_periodos | Canal de cobrança |
| tipo_canal | assinaturas_periodos | Agrupamento do canal, produzido no notebook 01 |
| tempo_casa_meses | assinaturas_periodos | Dias entre início pago e corte / 30,44 |
| idade | usuarios | Dias desde nascimento / 365,25; fora de 14–90, ausente |
| sexo | usuarios | Grafias normalizadas para F/M; demais ausentes |
| regiao | usuarios | UF mapeada para região brasileira |
| sistema | usuarios | Sistema operacional em minúsculas, sem espaços externos |
| relogio | usuarios | Campo relogio_conectado |
| canal_aquisicao | usuarios | Canal de aquisição original |
| nivel | onboarding | Nível declarado |
| dias_semana_pretendidos | onboarding | Primeiro número da resposta; fora de 1–7, ausente |
| dias_assinante_janela | assinaturas_periodos | Dias pagos dentro da janela, incluindo corte |
| treinos_semana | atividades | Número de treinos / (dias pagos na janela / 7); zero sem treino |
| minutos_semana | atividades | Soma da duração em minutos / semanas pagas; zero sem treino |
| dias_ativos_90d | atividades | Número de datas distintas com treino no período pago da janela |
| pct_ar_livre | atividades | Fração dos treinos de corrida, caminhada ou pedal |
| pct_video | atividades | Fração dos treinos funcional, força, yoga ou HIIT |
| pct_manha | atividades | Fração dos treinos iniciados entre 5h e 11h59 |
| pct_com_companhia | atividades | Fração com treino_com não vazio |
| pct_ultimos_30d | atividades | Treinos nos últimos 30 dias / total de treinos pagos na janela |
| ritmo_recente | atividades, assinaturas_periodos | `pct_ultimos_30d / (min(30, dias_assinante_janela) / dias_assinante_janela)`. Para quem tem até 30 dias pagos e treinou na janela, o índice vale 1 por construção. Acima de 30 dias, 1 é a referência de ritmo constante. |
| dias_sem_treinar | atividades | Dias inteiros entre último treino histórico e início do dia seguinte ao corte; teto de 180, inclusive sem histórico; pode incluir treino gratuito |
| origem_principal | atividades | Origem mais frequente dos treinos pagos na janela |
| sessoes_app_mes | uso_mensal | Soma de sessões nos meses elegíveis / número de meses elegíveis (1–3); só meses completos até o corte (num corte no meio do mês, o mês corrente fica de fora; sem mês completo pago, vazio); mês inicial inteiro, podendo incluir teste gratuito |
| seguidores | amizades | Contagem de registros como seguido até a data de corte |
| seguindo | amizades | Contagem de registros como seguidor até a data de corte |
| posts_90d | feed_posts | Contagem de posts na janela |
| curtidas_90d | feed_posts | Soma de curtidas dos posts na janela; não há data individual das curtidas no cálculo |
| tickets_90d | tickets_suporte | Contagem de tickets abertos na janela |
| tickets_cancelamento_90d | tickets_suporte | Tickets classificados como cancelamento |
| tickets_cobranca_90d | tickets_suporte | Tickets classificados como cobrança |
| tickets_tecnico_90d | tickets_suporte | Tickets classificados como técnico |
| cobrancas_recusadas_90d | pagamentos | Contagem de cobranças recusadas na janela, após deduplicação |
| renovacao_desligada | eventos_assinatura | Estado do último evento elegível até o corte: desligamento ou cancelamento web = verdadeiro; início, renovação ou religamento = falso; sem evento = falso |
| teve_treino_90d | atividades | treinos_semana > 0 |
| corte | parâmetro | Data de referência |

Proporções e origem principal ficam ausentes quando não há treino. Contagens sociais, de suporte e cobranças sem registros são zero. As janelas sociais e de atrito não são restringidas ao período pago. O uso mensal é adequado aos cortes de fim de mês utilizados; não permite separar dias gratuitos nem dias posteriores a um eventual corte intramensal.

## Variáveis adicionais nos notebooks

- `saiu_jul_set`: na coorte de junho, fim da assinatura até 30/09/2026; desfecho, não variável de agrupamento.
- `social`: log(1 + seguidores + seguindo + posts_90d) na matriz de sensibilidade; não integra o modelo principal.
- Receita mensal equivalente bruta e líquida: ver o [método de vínculo das cobranças](metodologia.md#receita-mensal-equivalente-por-segmento). As taxas e as situações de cobertura também saem no resumo do notebook 03.
- `segmento`: Recém-chegados por regra de tempo de casa; demais por K-means, conforme [metodologia](metodologia.md).

No agrupamento, as cinco variáveis são treinos_semana, sessoes_app_mes, dias_sem_treinar, ritmo_recente e pct_ar_livre. As quatro primeiras passam por log(1+x); ritmo ausente vira zero e pct_ar_livre ausente recebe a mediana da base do K-means. Todas são padronizadas. Os dados descritivos originais não são substituídos por essas imputações.
