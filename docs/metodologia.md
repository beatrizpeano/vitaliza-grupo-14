# Metodologia de análise

## Escopo e sequência

O objetivo é caracterizar os assinantes pagantes da Vitaliza e identificar diferenças de comportamento e oportunidades de retenção. O corte principal é 30/09/2026. A coorte de 30/06/2026 permite comparar perfis anteriores com saídas em julho–setembro.

1. [Notebook 01 — Base](../notebooks/01_contar_e_medir_a_base.ipynb): valida vínculos, duplicatas, datas e fusos; exclui contas internas pelo domínio de e-mail; reconstrói períodos pagos e série mensal. Ativo ao fim do corte: início pago até o corte e fim ausente ou posterior. Ativo no início do mês: início anterior ao dia 1 e fim no dia 1 ou depois (ou ausente). A saída corresponde ao fim do período, não simplesmente ao desligamento da renovação.
2. [Notebook 02 — EDA](../notebooks/02_eda.ipynb): constrói variáveis nos dois cortes com [features.py](../src/features.py), examina distribuições, correlações de Spearman e associações entre características de junho e saídas posteriores. Ver [dicionário](dicionario_variaveis.md).
3. [Notebook 03 — Segmentação](../notebooks/03_segmentacao.ipynb): aplica regra de ciclo de vida e agrupamento comportamental, caracteriza os segmentos e examina sinais de risco. Resultados em [saidas/segmentacao](../saidas/segmentacao/).

## Segmentação

Recém-chegados são assinantes com menos de três meses de casa (dias/30,44). Nos demais, K-means com quatro grupos usa cinco variáveis comportamentais, com transformação logarítmica de quatro delas, imputação e padronização descritas no dicionário. Tempo de casa e medidas sociais descrevem os grupos, mas não entram no modelo principal. A escolha de quatro grupos combina cotovelo, silhueta e interpretação de negócio. A estabilidade é examinada com sementes e subamostras; a sensibilidade considera cortes de dois e quatro meses, exclusão de pessoas sem treino e inclusão do índice social. Esses testes não demonstram estabilidade temporal.

## Interpretação e limites

- Treinos na janela consideram apenas o período pago; recência considera todo o histórico. Sessões do app são mensais e podem incluir teste gratuito no mês inicial.
- Associações históricas não estabelecem causalidade nem constituem probabilidades individuais calibradas de churn. A coorte de junho recebe a escala e os centros ajustados em setembro: é uma comparação retrospectiva, não validação prospectiva.
- Planos anuais podem permanecer ativos após desligar a renovação; a data de fim e o sinal de intenção devem ser analisados separadamente.
- A receita do notebook 03 ainda utiliza preço cheio e taxas de canal; não representa receita efetiva com descontos. A correção financeira é uma etapa posterior.
- As decisões de limpeza e exceções estão em [decisoes.md](../decisoes.md). As instruções de execução estão no [README](../README.md).

## Estado da revisão

Esta documentação descreve a implementação existente e o ajuste do filtro interno. A reprodução integral dos notebooks em ambiente limpo ainda está pendente. Não foram alterados cálculos de segmentação neste bloco documental.

## Receita mensal equivalente por segmento

Selecionamos a última ocorrência de início ou renovação do contrato vigente até o corte. Vinculamos a cobrança aprovada pela conta, pelo canal e pela data local de Brasília. Um registro ambíguo ou sem vínculo impede a publicação automática dos totais. A anuidade efetivamente cobrada é dividida por 12. O líquido aplica 15% para lojas, 3,5% para cartão e 0,99% para Pix Automático. Uma reversão integral comprovada pela cobrança negativa e pelo evento no mesmo dia recebe receita equivalente zero. O total conserva a regra da base ativa.

O notebook 03 também compara a saída dos Adormecidos por plano com um agrupamento ajustado somente em junho, como teste de robustez da classificação retrospectiva de setembro. A comparação é descritiva e depende das oportunidades de expiração no trimestre.

## Modelo de saída

[Notebook 04](../notebooks/04_modelo_saida.ipynb). **Pergunta:** a chance de cada assinante sair nos 60 dias seguintes ao corte (até 29/11/2026), como pede o enunciado.

**Desenho, com separação no tempo:** coortes de fim de mês, com variáveis calculadas só até a data (`src/features.py`) e resposta = fim da assinatura nos 60 dias seguintes. Treino 31/01, 28/02 e 31/03/2026 (42.076 linhas, 14,0% de saída); validação 31/05 (14.102; 12,1%); teste 31/07 (14.032; 10,5%). Uma coorte só entra num papel se a resposta dela era conhecida antes da coorte seguinte. O modelo final é refeito com as sete coortes de 31/01 a 31/07 e aplicado aos 14.753 ativos de 30/09. Os segmentos são ajustados em cada coorte, na própria data, com o procedimento do notebook 03. A data da próxima cobrança vem de `src/calendario.py`, com teste. `curtidas_90d` fica fora do modelo, porque a fonte não data as curtidas, e as categorias são codificadas só com o treino.

**Modelos:** regra "renovação desligada", regressão logística, árvore de decisão (profundidade 4), Random Forest e XGBoost, todos com semente fixa e um núcleo. O XGBoost tem a maior AUC-PR na validação (0,70) e é o escolhido. No teste: AUC 0,93 e AUC-PR 0,74 (logística 0,92 e 0,71; acaso 0,5 e 0,10). Como o anual só sai na renovação e quem desligou a renovação já avisou, a medida honesta de antecipação é a AUC no grupo difícil (mensais e anuais que renovam em 60 dias, com renovação ligada): 0,68. Sem as variáveis de contrato, a AUC cai para 0,81.

**Efeito da campanha por situação da renovação e por score:** o sorteio de agosto (PR #7) é separado pela renovação em 09/08 e pelo score do modelo de jan–mar na mesma data. Entre os mensais com a renovação ligada, o cupom reduziu a saída em 6,0 p.p. e o desafio em 4,1 p.p.; entre os que já tinham desligado, todos saíram, com ou sem cupom. No terço de maior score, o cupom reduziu 8,6 p.p.

**Política de intervenção (proposta ao grupo, para os PRs #9 e #10):** elegível a ação = mensal com renovação ligada; elegível a oferta paga = também no terço de maior score (limiar 0,179 em 30/09); o motivo principal é o orçamento: os R$ 40 mil não cobrem o cupom para todos os elegíveis (cerca de 1.100 cupons), e o score decide quem fica com ele; no terço alto a queda absoluta estimada também foi maior, embora os intervalos se sobreponham. Valor = queda absoluta × LTV − (contato + oferta × resgate), com o limite inferior com Bonferroni; reserva = contato + oferta inteira; canal push e e-mail, com contato de R$ 0,01 (seção 03). Com resgate de 25%, o desafio é a ação de maior valor; o cupom só a supera com resgate abaixo de 14%. Em 30/09: 6.107 elegíveis a ação e 2.036 a oferta paga; o anual e quem desligou a renovação ficam sem oferta paga. No teste, o terço alto dos mensais com renovação ligada teve 18,5% de saída, contra 7,4% nos demais.

**Exportação:** modelo, pré-processamento e política em `saidas/modelo/`; lote de 30/09 em `dados/processados/` (fora do git) por `python src/modelo_saida.py`, no contrato de [contrato_scores.md](contrato_scores.md).

**Limites:** coortes só de 2026; o score superestima a saída quando ela cai (0,144 contra 0,105 no teste; a calibração de Platt na validação corrige a média, mas a política não multiplica o score); os efeitos foram medidos por push e e-mail e em menos de 60 dias; o grupo com renovação desligada tem 48 pessoas no controle; os terços de score são exploratórios; o resgate do cupom é desconhecido; o modelo se apoia sobretudo no calendário do contrato, e importância não é causa.

## Motor de decisão

[`src/motor_decisao.py`](../src/motor_decisao.py), depois de `python src/modelo_saida.py`. Lê o lote de scores de 30/09 e o `saidas/modelo/politica.json` do notebook 04, e usa a mesma regra para o lote (`alocar`) e para um cliente (`decidir_cliente`). O app chama `recomendar`: quem está no lote recebe a decisão gravada em `dados/processados/decisao_corte_2026-09-30.parquet`, com controle, teste do anual e orçamento já resolvidos; um caso fora do lote é avaliado com o saldo disponível do orçamento.

**Regras.** Ação só para mensais com a renovação ligada (`elegivel_acao`); cupom só no terço de maior score entre eles (`elegivel_oferta_paga`). Quem já desligou a renovação não recebe ação: na campanha de agosto, todos saíram, com ou sem cupom. **Grupo "não acordar" (exclusão prudencial):** os 2.082 anuais que já desligaram a renovação não recebem contato. Na campanha de agosto, separando os anuais que renovavam na janela pela situação da renovação em 09/08 (análise da Luisa na revisão do PR #20, conferida a partir dos dados brutos):

| Anuais que renovavam na janela | Saída sem contato | Saída com contato |
|---|---:|---:|
| Renovação já desligada, todos os segmentos | 122/127 (96,1%) | 367/373 (98,4%), p = 0,16 |
| Renovação ligada, todos os segmentos | 19/194 (9,8%) | 48/516 (9,3%), p = 0,89 |
| Renovação ligada, Adormecidos | 5/38 (13,2%) | 29/89 (32,6%), p = 0,03 |
| Ao ar livre, com desafio¹ | 13/79 (16,5%) | 4/83 (4,8%), p = 0,02 |

¹ Todos os anuais Ao ar livre que renovavam na janela, com a renovação ligada ou desligada.

Entre os anuais que renovavam na janela e já tinham desligado a renovação em 09/08, quase todos saíram, com ou sem contato: o contato **não teve benefício demonstrado nesta amostra**. Isso não prova efeito nulo (p = 0,16, com poucos que ficaram), e ter desligado a renovação não prova que a decisão seja irreversível. A exclusão é prudencial: o contato teria custo sem retorno demonstrado. A versão anterior justificava o grupo com o contato "associado a mais saída" (Adormecidos com conteúdo, de 70,8% para 86,5%; Esporádicos com cupom, de 57,9% para 78,0%). Essa diferença vinha em boa parte da composição dos braços: entre os Adormecidos, 68% do controle já tinha desligado a renovação, contra 78% do braço de conteúdo; entre os Esporádicos, 60% contra 74% no cupom. O sinal de "sleeping dog" (lembrar a assinatura a quem paga sem usar pode antecipar a saída) aparece nos **Adormecidos anuais com a renovação ligada**. É exploratório: amostra pequena, Fisher exato, sem correção para múltiplos testes, medido com conteúdo, desafio e cupom (não com o plano de treino), e na mesma família de testes há recortes favoráveis, como o Ao ar livre com desafio. Nos mensais, quem já tinha desligado a renovação saiu 100% na amostra observada, com ou sem cupom.

O anual com a renovação ligada tem efeito inconclusivo; os de score ≥ 0,40 entram num teste sorteado, metade com plano de treino e metade sem contato. Em 30/09 são só 15 (7 e 8), 14 deles Adormecidos: é justamente o grupo do sinal acima. Por isso o teste fica como **demonstração operacional** do fluxo (sorteio, registro e mensagem), **sem disparo real** até haver um protocolo do anual pré-especificado e aprovado (sugestão da Milena na revisão do #22), e sem poder para medir efeito.

**Desenho de um teste próprio para o anual.** O grupo candidato são os anuais com a renovação ligada que renovam em 60 dias: 821 em 30/09. A saída de referência é a desse grupo nas coortes anteriores, 11,5% em 31/05 e 11,3% em 31/07. Com teste bilateral a 5% e poder de 80% (`tamanho_amostra` e `poder` do motor): com os 821 divididos ao meio, o menor efeito detectável é de 5,5 p.p.; para detectar 5 p.p. são 501 por braço; para 3 p.p., 1.536 por braço, o que pede juntar cerca de quatro coortes mensais. O teste deve fixar antes o efeito mínimo de interesse, a ação (plano de treino ou desafio) e a regra de parada, e não presumir que uma onda basta. Entre as ações permitidas, vale a de maior valor esperado, efeito × LTV − (canal + IA + oferta × resgate). O orçamento de R$ 40 mil reserva a oferta inteira; quando não cabe, o cupom fica com os de maior score. O canal é push e e-mail (R$ 0,01, seção 03 do enunciado), onde o efeito foi medido. **1.600 elegíveis ficam num controle sorteado, sem contato,** para medir o uplift real: com saída de 11,7% no controle da campanha e efeito esperado de 3,04 p.p. (4,05 p.p. × 75% de transferência), o teste pede cerca de 1.550 por braço para 80% de poder (bilateral, 5%; `tamanho_amostra`). O controle de 10% (611) da primeira versão não tinha esse poder (apontado pela Milena no PR #14). Os dois braços ficam acima do mínimo (4.507 tratados e 1.600 no controle), e o poder com braços desiguais (`poder`, coluna `poder_teste` dos cenários) é de 92% para o efeito esperado. Se o efeito real for o limite inferior conservador (1,26 p.p. × 75%), o poder cai para 17%: nesse caso, um resultado não significativo não prova que a ação não funciona. **O piloto de canais está adiado:** WhatsApp e CS custavam R$ 5.982 por onda sem efeito medido, e o primeiro teste é o da ação. `alocar(teto=TETO)` religa o piloto nos tetos do enunciado (1.500 WhatsApp e 300 CS, sorteados entre os tratados de maior score, com `braco_canal` gravado).

**Cenários** (`saidas/decisao/cenarios.csv`):

| Cenário | Efeito | Resgate do cupom | Contatos | Cupons | Custo esperado | Reserva | Retidos estimados | Valor líquido |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Conservador | limite inferior (Bonferroni) | 25% | 4.514 | 0 | R$ 48 | R$ 48 | 57 | R$ 13.964 |
| Base | medido | 25% | 4.514 | 0 | R$ 48 | R$ 48 | 183 | R$ 45.014 |
| Otimista | medido | 10% | 4.514 | 1.112 | R$ 4.041 | R$ 39.979 | 205 | R$ 46.418 |

Contatos: 4.507 mensais (desafio ou cupom) e 7 anuais no teste de plano de treino. No controle ficam 1.600 mensais e 8 anuais; 2.082 anuais ficam no grupo "não acordar". Com o controle maior e o grupo "não acordar", a onda contata menos pessoas (4.514 contra 5.770 na primeira versão) e o valor líquido estimado do cenário base cai de R$ 48.621 para R$ 45.014; em troca, o uplift passa a ser mensurável. Os valores são por onda e usam o efeito medido sem desconto de transferência.

Valor líquido = margem incremental estimada (retidos estimados × LTV de margem do mensal, R$ 247; não é receita nem caixa) − custo esperado. O custo de IA é o medido na chamada real do app ao Gemini (PR #9): 182 tokens de entrada e 32 de saída, a US$ 0,25 e US$ 1,50 por milhão (tarifa do nível padrão do `gemini-3.1-flash-lite`, consultada em 16/12/2026) e câmbio de R$ 5,74 (11/12/2026), ou **R$ 0,00054 por mensagem**. A premissa anterior era R$ 0,05, cerca de 90 vezes mais. Por onda, o custo esperado do cenário base cai de R$ 287 para R$ 50 (R$ 48 depois do grupo "não acordar"): quase tudo é o envio de e-mail (R$ 0,01 por contato). A medida vem de uma única mensagem de desafio, e mensagens de cupom podem usar mais tokens.

**KPIs da campanha:** queda da saída em 60 dias no tratamento contra o controle (uplift, por intenção de tratar), por ação; retenção dos elegíveis; custo por retido; retorno por real e payback contra o LTV.

**Limites.** O efeito vem de uma campanha (push e e-mail, 52 dias de janela) e é aplicado como queda absoluta igual para todos os elegíveis. O efeito de WhatsApp e CS não foi medido, e o piloto de canais ficou para depois do teste da ação. O LTV mede potencial de margem, não duração incremental comprovada. O resgate do cupom é desconhecido. O motor planeja uma onda de contato por mês.

## Extração de texto com IA

[`src/extracao_tickets.py`](../src/extracao_tickets.py) responde ao objetivo 5 do enunciado ("medir o valor de texto e imagem") com a primeira mensagem dos chamados de suporte (`tickets_suporte.csv`, `texto_cliente`): 4.422 chamados de 3.989 assinantes, mas só **301 textos distintos** depois de normalizar caixa e espaços, porque as mensagens se repetem com pequenas variações de digitação.

**Esquema combinado antes.** Três campos, cada um com uma lista fechada de valores: `motivo` (cobrança, técnico, conta, conteúdo, preço e plano, cancelamento, outro), `intencao_cancelar` (sim, não) e `tom` (negativo, neutro). A definição de cada valor vai no prompt, e a resposta é JSON validado contra o esquema: um id a menos ou um valor fora da lista recusa a chamada.

**Por que extrair, se o atendente já classifica.** A `categoria_atendente` é ruidosa: há chamados registrados como "cancelamento" que falam de cobrança duplicada, de GPS ou de aulas repetidas. A extração lê o que o cliente escreveu, e o script mede a concordância das duas classificações.

**Conferência.** 100 dos 301 textos distintos, sorteados na proporção da categoria do atendente (semente 42), são rotulados à mão pelo grupo em `dados/processados/extracao/rotulagem_tickets.csv`, sem ver a categoria do atendente. O acerto é medido campo a campo. O custo vem dos tokens informados pela API, por texto distinto, por assinante com chamado e por ativo.

**Valor para a previsão.** As variáveis entram no XGBoost do notebook 04 (mesmas coortes, parâmetros e separação no tempo), contadas nos chamados dos 90 dias até o fim do dia de cada corte: chamados por motivo extraído, se pediu para cancelar e quantos tiveram tom negativo. A comparação é a AUC no teste de julho com e sem essas variáveis, no total e entre os de renovação ligada.

**Privacidade.** Antes de qualquer envio, o texto passa por uma máscara que troca e-mail, link, CPF, telefone e números de 4 ou mais dígitos por marcadores. Para a API vão só a posição no lote e o texto mascarado: o `id_texto` fica deste lado. Um teste confere que esses dados, inseridos num texto de exemplo, não chegam ao pedido. Na base inteira, nenhum dos 4.422 textos tem esses dados nem qualquer dígito (`saidas/extracao/privacidade.csv`). Nomes próprios não são detectados pela máscara.

**Resultado** (`saidas/extracao/`, extração de 16/12/2026 com `gemini-3.1-flash-lite`, já com a máscara):

| Medida | Valor |
|---|---|
| Acerto da IA contra a rotulagem à mão (100 textos) | motivo 93% (kappa 0,91), intenção de cancelar 100% (kappa 1,00), tom 88% (kappa 0,71) |
| Acerto de quem respondesse sempre a classe mais comum | motivo 33% (técnico), intenção de cancelar 89% (não), tom 78% (negativo) |
| Acerto do atendente no motivo, nos mesmos textos | 61%, kappa 0,53 (69% fora de `duvida_geral`, que não tem equivalente no esquema) |
| Acerto no motivo **cancelamento** (11 textos) | IA 5 de 11 (as outras 6 foram para cobrança); atendente 11 de 11; `intencao_cancelar` da IA marcou os 11 (`acerto_por_classe.csv`) |
| Matriz de confusão e distribuição das classes | `matriz_confusao.csv` (IA nos três campos e atendente no motivo, contra os mesmos rótulos) e `distribuicao_classes.csv` |
| Concordância do atendente com a IA, na base inteira | 63% (3.870 chamados fora de `duvida_geral`) |
| Volume e tokens | 301 textos distintos em 16 chamadas; 10,5 mil tokens de entrada e 10,8 mil de saída (cerca de 71 por texto) |
| Custo projetado em produção e custo cobrado | R$ 0,11 no total (R$ 0,00003 por assinante com chamado); cobrado R$ 0, no nível gratuito |
| Modelo de saída no teste de julho, sem → com as variáveis | AUC 0,9272 → 0,9271; AUC-PR 0,7437 → 0,7433; grupo difícil do notebook 04, AUC 0,6769 → 0,6770 e AUC-PR 0,2204 → 0,2202 |

- **O ponto fraco da IA é o cancelamento.** Os 93% escondem justamente o motivo que mais interessa ao CS: dos 11 textos rotulados como cancelamento, a IA acertou 5 e pôs 6 em cobrança, como "quero o reembolso, não uso mais"; o atendente acertou os 11. O campo `intencao_cancelar` pegou os 11. **Recomendação de uso:** para achar quem quer sair, usar `intencao_cancelar`, e não o `motivo`. O `motivo` da IA serve para separar cobrança, técnico, conta, conteúdo e preço, onde acertou de 93% a 100% por classe, contra 0% a 82% do atendente (apontado pela Luisa na revisão).
- **Tom com referência.** Como 78 dos 100 textos são negativos, responder sempre "negativo" já daria 78%. Os 88% da IA ficam acima disso, com kappa de 0,71: concordância boa, não excelente.
- **Acerto.** As divergências do motivo são sistemáticas: "quero o reembolso, não uso mais" foi rotulado à mão como cancelamento e classificado pela IA como cobrança, e "app pede login toda hora", como conta e técnico. No tom, a IA chama de neutras queixas que a rotulagem tratou como negativas. O prompt não foi ajustado depois da conferência, para que a amostra rotulada continue servindo de teste. Uma primeira rodada, sem a máscara, deu 91%, 100% e 87%; entre as duas, o motivo bateu em 95% dos textos e o tom em 99%, o que mostra que a resposta varia um pouco mesmo com temperatura zero.
- **Valor para a previsão.** A extração classifica o chamado melhor do que o atendente, mas não melhora a previsão de saída, nem no grupo difícil (quem ainda não avisou que vai sair). Só 11,9% dos ativos de julho tiveram chamado nos 90 dias anteriores, e o modelo já tem a contagem de chamados por categoria, a renovação e o uso. A versão sem as variáveis reproduz o notebook 04: 58 variáveis, 406 árvores, AUC 0,9272 e 0,677 no grupo difícil. Recomendação: manter o modelo sem as variáveis extraídas.
- **Custo projetado e custo cobrado.** O projetado usa a tarifa do nível padrão do `gemini-3.1-flash-lite` (US$ 0,25 por milhão de tokens de entrada e US$ 1,50 de saída, já com os de raciocínio; página de preços da API do Gemini, consultada em 16/12/2026) e câmbio de R$ 5,74 (11/12/2026): é o que custaria em produção. O cobrado é o que a conta do Google registrou de fato: **R$ 0**, porque a chave usada é do nível gratuito (o `.env` pode informar outro valor em `VITALIZA_CUSTO_COBRADO_RS`). O custo é baixo porque as mensagens se repetem: 4.422 chamados viram 301 textos.
- **Conclusão.** Para prever quem sai, o texto dos chamados não paga a extração, porque o ganho é nulo. O uso possível é dar um motivo por cliente para o CS e para o briefing da mensagem, a custo baixo, mas o ganho nessa frente é hipótese a testar no piloto, não benefício medido.

**Limites.** A primeira rotulagem foi individual (Beatriz), sem ver a categoria do atendente nem a resposta da IA. Uma segunda rotulagem independente, de 30 dos 100 textos, por outra integrante, mede a concordância entre rotuladores. A planilha ia sem os rótulos da primeira e sem a resposta da IA, mas a rotuladora já conhecia os resultados agregados (ela tinha revisado o PR, que citava, por exemplo, os 6 cancelamentos que a IA pôs em cobrança); a concordância em cancelamento é a que mais pede essa leitura. Concordância bruta e kappa de Cohen por campo (`python src/extracao_tickets.py segunda` sorteia os textos, só com o código e o texto; `concordancia` calcula). A Luisa rotulou os 30 em 16/12 (`saidas/extracao/concordancia_rotuladores.csv`):

| Campo | Concordância entre Beatriz e Luisa | Kappa | Acerto da IA contra a Beatriz (100 textos) |
|---|---:|---:|---:|
| Motivo | 93% (28 de 30) | 0,92 | 93%, kappa 0,91 |
| Intenção de cancelar | 97% (29 de 30) | 0,89 | 100% |
| Tom | 87% (26 de 30) | 0,58 | 88%, kappa 0,71 |

No **motivo**, as duas pessoas concordam tanto quanto a IA concorda com a primeira rotulagem: o gabarito é confiável, e os 93% da IA ficam no nível de um segundo rotulador humano. As duas divergências são entre técnico, conta e conteúdo em textos curtos ("não consigo entrar na minha conta"; "a rota sai toda torta"), e a mesma frase com erros de digitação diferentes chegou a receber rótulos diferentes da mesma pessoa. Nos textos de reembolso ("quero o reembolso, não uso mais"), as duas marcaram cancelamento: o erro da IA nesse motivo se confirma. Na **intenção de cancelar**, a única divergência é "o preço aumentou?". No **tom**, a concordância entre pessoas é moderada (kappa 0,58): "meu pix não passou, o que faço" e "cobraram duas vezes?? quero entender" dividem as duas entre neutro e negativo. O acerto da IA no tom depende de quem rotulou e deve ser lido com cautela. A amostra positiva é pequena: só 11 dos 100 textos têm intenção de cancelar (e 11 o motivo cancelamento), então os 100% e o 5 de 11 têm intervalo largo. A comparação com o atendente é entre taxonomias diferentes: a `categoria_atendente` foi traduzida para o esquema, e `duvida_geral` não tem equivalente. O custo projetado vale para esta base, em que os 4.422 chamados se reduzem a 301 textos distintos; com mensagens mais variadas em produção, o número de textos a extrair e o custo crescem (no limite, um por chamado, cerca de 15 vezes mais). (Ressalvas da Milena na revisão final.) A máscara não detecta nomes próprios. `pesquisa_saida.csv` é respondida depois da saída e não entra no modelo. Posts e questionário de entrada ficam fora desta primeira rodada; os mapas de calor estão na seção seguinte.

## Mapas de calor: pixels e IA

[`src/extracao_imagens.py`](../src/extracao_imagens.py) completa o objetivo 5 do enunciado com a parte de imagem: os mapas de calor das rotas ao ar livre (`heatmaps_90d/`, um PNG de 192 × 192 por assinante, 12.426 em 31/07 e 13.047 em 30/09). O enunciado pede ler a imagem "contando pixels por cor" ou "com um modelo que interpreta imagem" e comparar os dois caminhos.

**Pixels (todas as imagens, sem tarifa de API).** A rota é amarela, laranja ou vermelha; o fundo estilizado (bege, ruas brancas, avenidas amarelo-claro, parques verdes, água azul) tem vermelho menos azul de no máximo 60, e a rota passa de 70 (conferido em 400 mapas e visualmente). De cada mapa saem cinco medidas: cobertura da rota (`rota_pct`), calor médio e no percentil 90 (de 0 no amarelo a cerca de 0,73 no laranja forte: quanto a pessoa repete o mesmo trecho), trechos (manchas conectadas de 5 pixels ou mais) e espalhamento (diagonal da área com rota sobre a diagonal do mapa). Só 5 mapas de 31/07 e 6 de 30/09 não têm rota visível.

**IA (amostra de 100 mapas de 31/07).** O Gemini (`gemini-3.1-flash-lite`, o mesmo do app) lê cada mapa em três campos fechados: `variedade_rotas` (uma, poucas, muitas), `repeticao` (baixa, média, alta) e `ambiente` (parque, ruas, misto). A amostra é estratificada pelos tercis de trechos e calor (semente 42). A imagem vai ampliada para 384 × 384 e sem o nome do arquivo (o `user_id`); o id é a posição no lote. 30 dos 100 mapas são rotulados à mão para medir o acerto. A amostra de 100 é 0,8% dos 12.421 mapas de 31/07 com rota.

**Envio das imagens à API.** Só vai a imagem, sem o nome do arquivo. Segundo o dicionário, o mapa de fundo é estilizado e não corresponde a ruas reais, mas o desenho da rota ainda é um padrão individual. O envio de 100 mapas foi feito com a chave do grupo no nível gratuito; usar a IA em todos os mapas, ou em produção, depende de autorização do grupo e da empresa para esse tipo de dado.

**Valor para a previsão.** O modelo oficial treina em jan–mar, quando não há imagem, então as variáveis de mapa não podem entrar nele. A medida possível é na coorte de 31/07 (a única data com imagem e saída em 60 dias conhecida): validação cruzada estratificada em 5 dobras, com os parâmetros do XGBoost do notebook 04, com e sem as variáveis de pixel. É uma comparação **exploratória** dentro de uma só coorte, não uma validação temporal independente como a do notebook 04. Quem não tem mapa (1.606 dos 14.032) recebe zero e uma marca `mapa_tem`.

**Resultado** (`saidas/imagens/`):

| Medida | Valor |
|---|---|
| Modelo na coorte de 31/07, sem → com as variáveis de pixel (média de 5 dobras) | AUC 0,9264 → 0,9278; AUC-PR 0,7420 → 0,7446; grupo difícil 0,6766 → 0,6835 |
| Ganho por dobra | AUC melhora em 4 de 5 dobras e empata na terceira (0,9210 nas duas versões, `comparacao_modelos_dobras.csv`); +0,0015 em média, desvio entre dobras de 0,008; grupo difícil, +0,007 |
| Concordância da IA com os pixels (100 mapas) | variedade 53%, repetição 49% (o acaso, com três classes, fica perto de 33%) |
| Acerto contra a rotulagem à mão (30 mapas), IA e pixels, com IC de 95% (Wilson) | variedade: IA 77% (59% a 88%), pixels 67% (49% a 81%); repetição: IA 70% (52% a 83%), pixels 50% (33% a 67%); ambiente (só a IA): 70% (52% a 83%) |
| IA contra pixels nos mesmos mapas (McNemar exato nos pares discordantes) | variedade: só a IA acerta 7, só os pixels 4, p = 0,55; repetição: só a IA acerta 8, só os pixels 2, p = 0,11 |
| Tokens e custo da IA | 111,7 mil tokens de entrada e 4,8 mil de saída em 10 chamadas (cerca de 1.100 por mapa); projetado R$ 0,002 por mapa, ou R$ 51 para todos os 25.473; cobrado R$ 0 (nível gratuito) |
| Custo dos pixels | sem tarifa de API; o custo é o processamento local (as 25.473 imagens rodam em minutos num notebook) |

- **Pixels.** Ganho pequeno: as medidas de rota acrescentam um pouco ao modelo em 4 de 5 dobras (na outra, empate), sobretudo em quem ainda não avisou que vai sair, mas a diferença é menor que a variação entre dobras e vem de uma comparação exploratória. **O modelo oficial continua sem imagens** até haver mapas nas datas de treino e uma validação temporal.
- **IA x pixels.** A concordância entre os dois é baixa, e a rotulagem à mão mostra que quem erra mais são os pixels. Na variedade, eles contam como um só trecho uma rede de rotas que se cruzam: dos 10 mapas rotulados como "muitas", os pixels acertam 3 e a IA, 7. Na repetição, os tercis do calor médio põem em "baixa" mapas que a rotulagem viu como médios ou altos (10 de 25). A IA erra mais entre vizinhos (alta e média, misto e parque). Os intervalos da IA e dos pixels se sobrepõem nos dois campos, e o teste pareado também não separa as duas fontes (McNemar, p = 0,55 e 0,11): com 30 mapas e uma só rotuladora (Beatriz, rotulagem individual e sem ver as medidas nem a IA), a vantagem da IA é indicativa, não demonstrada. Uma segunda rotulagem dos mesmos 30 mapas, pelo Vitor, sem ver os rótulos da primeira, a IA nem as medidas, mede a concordância entre rotuladores (`python src/extracao_imagens.py concordancia`, concordância bruta e kappa de Cohen por campo; resultado na tabela abaixo).
- **Segunda rotulagem (Vitor, 17/12).** Concordância com a primeira: variedade 87% (kappa 0,80), ambiente 93% (0,87) e **repetição 43% (0,21)** (`saidas/imagens/concordancia_rotuladores.csv`). Na repetição a divergência é de critério, não de leitura: dos 16 mapas que a Beatriz marcou como "alta", o Vitor marcou 14 como "média". A fronteira entre laranja e vermelho, que define "alta", é subjetiva. **Consequência:** o gabarito da repetição não é confiável, e a vantagem da IA nesse campo (70% contra 50%) não se sustenta: contra a rotulagem do Vitor, IA e pixels acertam os dois 43% (McNemar, p = 1,0). Na variedade, o resultado se repete com o segundo rotulador (IA 77%, pixels 67%, p = 0,58) e, nos 26 mapas em que os dois rotuladores concordam, IA 81% e pixels 73%. Para usar a repetição, a definição precisa de uma referência objetiva (por exemplo, a cor máxima medida nos pixels), e não da leitura de uma pessoa.
- **Custo e escolha.** A imagem custa cerca de 15 vezes mais tokens que um chamado de suporte. O caminho dos pixels não tem tarifa de API, cobre todos os mapas e é o único testado no modelo. O ganho dos pixels **não comprova** ganho das variáveis da IA, que existem só para 100 mapas e não entraram no modelo. A IA parece ler melhor a variedade de rotas (o resultado se repete com os dois rotuladores); na repetição, nem a IA nem os pixels têm gabarito confiável e, a R$ 51 para todos os mapas, seria viável para descrever o cliente no briefing da mensagem; o valor dessa personalização é hipótese a testar, não benefício medido.

## Entregas

**Entrega final (até 18/12/2026, 23h59), na pasta pública do grupo no Google Drive, com o link enviado por cada integrante na Adalove:**

- **Negócios · Plano de Intervenção de Risco:** o deck. Os números vêm do [business case](business_case_retencao.md), da [planilha de ROI](Vitaliza_ROI.xlsx), da [evolução das personas](evolucao_personas.md) (Slide 2), das [referências do modelo](referencias_modelo.md) (threshold, precisão, recall e clientes do Slide 4) e do motor (`saidas/decisao/`).
- **Tecnologia · aplicativo web preditivo-generativo:** [guia do app](app_vitaliza.md). O XGBoost é treinado no notebook 04 e salvo em `saidas/modelo/`; o app carrega esse modelo e recalcula o score do cliente a cada consulta, sobre as variáveis do corte (`--variaveis`), e confere com o lote, cuja decisão vem do motor. Com o lote real (pseudonimizado), a mensagem usa a GenAI simulada, para que nenhum dado de cliente vá à API; a chamada real ao Gemini foi validada com perfis fictícios. Nenhum contato é enviado.
- **Anexos:** [A · Diário de decisões](anexos/anexo_a_diario_decisoes.md) e [B · Registro de uso de IA](anexos/anexo_b_registro_ia.md).
- **Repositório:** este, com o histórico de PRs revisados por outro integrante.

Seguindo a orientação do professor (16/12/2026), os números do passo a passo do roteiro que divergem do enunciado ou dos dados do grupo não são usados: a base de cerca de 28 mil, o churn de 10,2%, o LTV de R$ 287, o CAC de R$ 142 e as estimativas da CFO para os caminhos A e B. O que não contradiz o enunciado foi mantido como referência da decisão, como a verba de R$ 600 mil do Conselho, contra a qual o business case recomenda uma validação enxuta. O CAC é o do enunciado, R$ 118.

**Entrega parcial (07/11/2026):**

- [Executivo](../saidas/relatorio_executivo_vitaliza.pdf) para leitura de negócio.
- [Relatório técnico](../saidas/relatorio_segmentacao_vitaliza.docx) com método, diagnósticos e perfis completos.

## Receita

O grupo usa R$ 405.500,81 como receita líquida mensal equivalente em 30/09/2026 (`src/receita.py`). A conferência independente (`src/receita_conferencia.py`) confirma o valor nas 14.719 contas comuns. Detalhes em [revisao_financeira_milena.md](revisao_financeira_milena.md).


## Campanha de agosto — uplift e viabilidade financeira

### Metodologia

- Análise ITT dos 14.120 participantes sorteados.
- Desfecho: fim da assinatura entre 10/08 e 30/09.
- Sensibilidade com início em 11/08.
- Plano reconstruído pelos períodos contratuais.
- Segmentação anterior à campanha, em 09/08.
- Exclusão de sessoes_app_mes para evitar vazamento intramensal.
- Segmentos históricos com quatro variáveis, não diretamente equivalentes aos do notebook 03.
- Teste exato de Fisher e Bonferroni.
- Família principal de seis comparações plano x intervenção, definida após revisão dos resultados.
- Subgrupos exploratórios corrigidos separadamente.
- A segunda janela é sensibilidade, não nova família de testes.

### Resultados

- Cupom mensal: uplift de 5,64 p.p.; p ajustado de 0,000019.
- Desafio mensal: uplift de 3,46 p.p.; p ajustado de 0,033.
- Conteúdo mensal: efeito inconclusivo.
- Anual: apenas 1.225 dos 8.341 participantes podiam renovar na janela.
- Cupom nos anuais elegíveis: -5,91 p.p., IC95% de -13,73 a +1,92 p.p.
- Sleeping dogs: hipótese exploratória, não conclusão causal confirmada. Separando os anuais pela situação da renovação em 09/08, quem já desligou sai quase todo, com ou sem contato; o sinal aparece só nos Adormecidos anuais com a renovação ligada (seção do motor de decisão, grupo "não acordar").

### Viabilidade financeira

LTV de margem estimado: R$ 246,62 no mensal e R$ 620,94 no anual.
Receita líquida no corte de 09/08 e churn ponderado de abril a julho.
Custo mensal de servir: R$ 4,20.

Resultado estimado por mil contatos mensais:
- Desafio: R$ 8.516.
- Cupom com 10% de resgate: R$ 10.308.
- Cupom com 25% de resgate: R$ 4.921.
- Cupom com 50% de resgate: -R$ 4.056.

Anual inconclusivo, sem projeção financeira.

### Limitações

O LTV representa potencial financeiro, não duração incremental comprovada.
Taxa real de resgate desconhecida. Custo máximo do cupom considera
concessão integral mais contato. Custos de IA e operação não incluídos.
Não extrapolar efeitos de email/push para WhatsApp ou CS sem teste.
A janela observada é inferior a 60 dias.
Avisos numéricos do KMeans ocorreram no ambiente local, embora
as verificações de finitude tenham passado e o revisor tenha
reproduzido os resultados. A estabilidade dos clusters requer validação.

### Reprodução

Após executar os notebooks 01 a 03, rodar na raiz:

    python src/segmentacao_historica.py
    python src/uplift_segmentado.py
    python src/uplift_financeiro.py

Resultados disponíveis em saidas/uplift/.
