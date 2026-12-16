# Anexo B · Registro de uso de IA

Grupo 14 · Case Vitaliza

Cada entrada traz a ferramenta, para quê, um trecho do que a IA propôs e o que o grupo manteve, mudou ou descartou, com o motivo.
Cada integrante registra os próprios usos; Beatriz consolida.

## Como o grupo usou IA

Estas regras valeram para todo o trabalho e estão no [AGENTS.md](../../AGENTS.md):

- **Plano antes de tarefas com mais de um passo:** a IA apresenta o plano e só executa depois da aprovação de quem pediu.
- **Números à mostra:** linhas antes e depois de cada filtro e de cada junção. Toda decisão de limpeza vai para o `decisoes.md`, com motivo, critério e quantidade de linhas.
- **Nada sem revisão humana chega à `main`:** cada mudança passa por um PR revisado por outro integrante. Revisões e comentários redigidos com IA só eram publicados depois que a pessoa aprovava o texto.
- **Dados e chaves:** os dados brutos não são alterados, dados individuais (`user_id`) não vão para o git, e chaves de API ficam só no `.env`, que nunca é exibido.
- **Quando o dicionário não esclarece uma coluna,** a IA diz o que não encontrou, em vez de supor.

**Ferramentas:** Beatriz e Luisa usaram o Claude Code (Anthropic); Vitor usou o ChatGPT e o Codex (OpenAI); Milena usou o ChatGPT (OpenAI).

**Rastreabilidade:** os commits feitos com o Claude Code têm a linha `Co-Authored-By: Claude` (31 na `main` em 13/12/2026). As linhas do `decisoes.md` feitas com IA dizem "Claude, plano aprovado por Beatriz". Os usos com ChatGPT e Codex são identificados pelos PRs e commits citados em cada seção.

---

## Beatriz · Claude Code (Anthropic), no terminal e no app desktop

Os usos de outubro e novembro estão registrados nos commits e no `decisoes.md`, mas a conversa com a IA não foi guardada. Nesses casos, o trecho é o que ficou registrado, e não o texto literal da IA.
Os usos de dezembro têm o texto literal, tirado das revisões e comentários publicados nos PRs ou da sessão de trabalho.

| # | Data | Para quê | O que a IA propôs (trecho) | O que o grupo fez | Por quê |
|---|---|---|---|---|---|
| B1 | 22–25/10/2026 | Inventário do data room e limpeza da base (notebook 01) | Registrado no `decisoes.md`: "Cobranças gravadas duas vezes [...] Remover (manter a 1ª cópia)"; horários de lojas em UTC convertidos para Brasília; contas internas excluídas. *Sem texto literal guardado.* | **Manteve**, depois de conferir as contagens | As contagens batiam com os números do enunciado (ponto de conferência do notebook 01) |
| B2 | 07–12/11/2026 | EDA e segmentação da entrega parcial | k-means único com tempo de casa e índice social, com teste do cotovelo para escolher k (commits `0f47746` e `d0f29be`). *Sem texto literal guardado.* | **Descartou em 10/12** | A devolutiva mostrou que as taxas penalizavam os novos, e o desenho ficou instável (67,7% e 60,5% de estabilidade). Ver Anexo A, decisões 1 e 2 |
| B3 | 10/12/2026 | Corrigir as medidas de uso e refazer a segmentação | Duas opções de desenho para o grupo escolher: k-means com k = 4 em todos ("B") ou Recém-chegados por regra e k-means nos demais ("híbrido"), com silhueta, ARI e sensibilidade de cada uma (registrado no `decisoes.md`). | **Manteve a opção híbrida**, escolhida pelo grupo | Silhueta 0,35 contra 0,23 e estabilidade de 94% a 97%. A escolha final entre as duas foi do grupo, não da IA |
| B4 | 12/12/2026 | Comparar os dois cálculos de receita (revisão do PR #3) | Código de `src/comparar_receitas.py`: "Compara, conta a conta, os dois cálculos de receita mensal equivalente em 30/09/2026." | **Manteve** e entregou à Milena, que incorporou ao PR #3 | A comparação mostrou valores idênticos nas 14.719 contas comuns e explicou a diferença em 34 contas |
| B5 | 12/12/2026 | Revisar a análise da campanha de agosto (PR #7) | "Dividindo o uplift pela saída do controle: cupom no mensal reverte 39% das saídas, desafio no mensal 24%, e no anual a reversão é zero." | **Mudou:** o 39% do mensal foi mantido; o "zero" do anual foi **descartado** | O Vitor mostrou que só 1.225 dos 8.341 anuais podiam sair na janela; o resultado é inconclusivo. Beatriz publicou a correção no PR #7 (Anexo A, decisão 7) |
| B6 | 12/12/2026 | Diagnosticar por que a segmentação de 09/08 mudava (revisão do PR #7) | "O `uso_mensal.csv` é mensal, e `montar_features("2026-08-09")` soma o mês de agosto inteiro, incluindo aberturas depois de 09/08." A correção proposta foi usar só meses completos até o corte (PR #8). | **Manteve**, com testes sintéticos acrescentados antes do merge | A correção não muda nada nos cortes de fim de mês e elimina o vazamento em 09/08 (Anexo A, decisão 4) |
| B7 | 12/12/2026 | Revisar o modelo de saída (PR #5) | "Quem já tinha desligado a renovação saiu todo, com ou sem cupom. [...] usar reversão por situação da renovação: 0 para quem desligou e cerca de 52% (cupom) para quem está com ela ligada." | **Manteve**: virou a regra de elegibilidade do modelo e do motor | A separação foi refeita pela Luisa no notebook 04 e conferida pelo grupo (Anexo A, decisão 6) |
| B8 | 12/12/2026 | Revisar a versão final do PR #5 | "O texto diz que 'o enunciado não dá o custo de push e e-mail', mas a seção 03 dá: push com 'custo desprezível' e e-mail a R$ 0,01 por envio." | **Manteve**: a Luisa corrigiu no PR #11 | Conferido no enunciado. A reserva dos contatos caiu de R$ 2.443 para R$ 61 |
| B9 | 13/12/2026 | Escrever o motor de decisão (PR #12) | Primeira versão: "Uma só fonte de regras para o lote inteiro (alocar) e para um cliente (decidir_cliente, usado pelo app)." | **Mudou** depois da revisão: o app passou a usar `recomendar`, que segue a decisão gravada no lote | O Vitor apontou a divergência de orçamento e a Luisa encontrou 885 divergências no lote: 611 do controle mensal e 274 do tratamento anual (Anexo A, decisão 8) |
| B10 | 13/12/2026 | Revisar o app (PR #9) | "Hoje o pedido à API leva só o segmento e o texto de referência. [...] vale montar o prompt com o que o motor e o lote já dão, sem dados pessoais." | Publicado como comentário; **em andamento** no PR #9 | Proposta de mudança no prompt da GenAI; a decisão é do Vitor e do grupo |

**Erros da IA que o grupo pegou**

- **B5:** a afirmação "no anual a reversão é zero" estava errada, e o Vitor a corrigiu na revisão.
- **Revisão de uma versão antiga:** uma revisão do PR #7 redigida com a IA foi publicada 28 segundos depois de um commit novo da Milena e comentava a versão anterior. Beatriz conferiu a versão nova antes de aprovar.
- **Texto do motor:** na primeira versão do ajuste do motor, a IA descreveu os braços do piloto como "do mesmo tamanho", mas eles são de 300, 1.500 e 1.800. O texto foi corrigido antes do commit.

---

## Vitor · ChatGPT e Codex (OpenAI)

Usei o ChatGPT para discutir a revisão do case e o Codex para implementar, testar e documentar os ajustes no repositório, além de apoiar as revisões de PR. A coluna de propostas traz sínteses dos registros, exceto quando indicada como citação literal do código.

| # | Data | Para quê | O que a IA propôs (trecho ou síntese) | O que o grupo fez | Por quê / evidência |
|---|---|---|---|---|---|
| V1 | 12/12/2026 | Revisar a EDA e adaptar o relatório à devolutiva | Abrir o executivo com o perfil dos assinantes, manter a metodologia no relatório técnico e contextualizar o indicador de ritmo dos Esporádicos | **Manteve** a separação entre executivo e técnico, com ressalva na interpretação | A mediana de 5 treinos entre Esporádicos com ritmo acima de 1, contra 10 no restante, pedia contexto. O indicador isolado não comprovava retomada. [PR #2](https://github.com/beatrizpeano/vitaliza-grupo-14/pull/2) |
| V2 | 12/12/2026 | Calcular a receita mensal equivalente pelo contrato vigente | Vincular o evento de início ou renovação à cobrança efetiva, usar a taxa do canal e ratear o pagamento anual em doze meses | **Manteve** como cálculo oficial e preservou a conferência independente da Milena | R$ 405.500,81 líquidos e 14.753 pagantes com cobrança vinculada. Os valores nas 14.719 contas em comum bateram na comparação. [PR #2](https://github.com/beatrizpeano/vitaliza-grupo-14/pull/2) e [PR #3](https://github.com/beatrizpeano/vitaliza-grupo-14/pull/3) |
| V3 | 12/12/2026 | Revisar o efeito da campanha no anual | Separar quem podia renovar na janela e retirar a projeção financeira do anual diante da incerteza | **Mudou** a interpretação para inconclusiva | Só 1.225 dos 8.341 anuais podiam renovar na janela. Entre os elegíveis, o intervalo de confiança do cupom inclui zero. As saídas revisadas foram reproduzidas. [Revisão do PR #7](https://github.com/beatrizpeano/vitaliza-grupo-14/pull/7#pullrequestreview-6314485887) |
| V4 | 12/12/2026 | Revisar o modelo e combinar a entrada dos scores com o app | Usar horizonte de 60 dias e coortes temporais, definir limiar na validação, corrigir o calendário de fim de mês e gerar o lote local com uma visão pseudonimizada | **Manteve** os ajustes de modelagem e a exportação local proposta na revisão | O calendário passou a calcular a cobrança pela data de início. O app consome códigos de caso e os campos de elegibilidade do lote. [PR #5](https://github.com/beatrizpeano/vitaliza-grupo-14/pull/5) |
| V5 | 13/12/2026 | Revisar a paridade entre o app e o motor | Testar um perfil com orçamento apertado e identificar separadamente o braço de push/e-mail do piloto | **Mudou** a interface do motor e a marcação do piloto | Antes do ajuste, para saldo de R$ 1, a decisão individual recomendava um cupom com reserva de R$ 35,97. Após o ajuste, retorna desafio com reserva de R$ 0,06. O CSV também passou a marcar os três braços. [Revisão do PR #12](https://github.com/beatrizpeano/vitaliza-grupo-14/pull/12#pullrequestreview-6321639340) |
| V6 | 13/12/2026 | Integrar a consulta do lote ao app | Consultar a decisão já registrada pelo motor e manter a chave de correspondência local no servidor | **Manteve** no app e validou a consulta | O teste local carregou 14.753 perfis reais e preservou ação, canal, grupo, custo e reserva. O controle ficou sem mensagem. A maior reserva dos cenários foi R$ 39.975,87. [PR #9](https://github.com/beatrizpeano/vitaliza-grupo-14/pull/9) |
| V7 | 14/12/2026 | Demonstrar a redação personalizada sem credencial de API | Montar um briefing com segmento, plano, faixa de risco, motivo e ação, incluindo dias até renovação quando disponíveis. Trecho literal da instrução em `src/app_genai.py`: “Use o briefing para adaptar o exemplo, sem citar score, faixa de risco ou motivo interno ao cliente.” | **Manteve a demonstração simulada** e separou o custo projetado da medição real. A revisão do #9 foi solicitada | Os 51 testes passaram. Dois perfis produziram briefs diferentes, e uma resposta de teste com 50% de desconto voltou à mensagem de referência. A tela exibiu o briefing e o rascunho simulado sem chamada externa nem medição de tokens. [PR #9](https://github.com/beatrizpeano/vitaliza-grupo-14/pull/9) |
| V8 | 15/12/2026 | Validar a geração real no aplicativo | Integrar o Gemini 3.1 Flash-Lite com o briefing por perfil e preservar a mensagem de referência se houver falha ou divergência na oferta | **Manteve** o Gemini para a demonstração com perfil fictício e a GenAI simulada na consulta ao lote | A chamada do DEMO-01 gerou o rascunho de desafio com 182 tokens de entrada e 32 de saída. O app exibiu R$ 0,00 no cenário gratuito. A validação do lote do case foi feita separadamente. [PR #9](https://github.com/beatrizpeano/vitaliza-grupo-14/pull/9) |
| V9 | 15/12/2026 | Validar o cupom gerado com a política oficial | Aplicar a decisão do motor a um cenário fictício inspirado no notebook 04 e mostrar o score usado no briefing | **Manteve** o perfil fictício e a reserva integral do cupom | O Gemini gerou um rascunho com 30% de desconto por três meses no plano mensal. O DEMO-M01 passou o score fictício de 0,65 no briefing. O app exibiu reserva de R$ 35,92, consumo de 200 tokens de entrada e 38 de saída e R$ 0,00 no cenário gratuito. [PR #9](https://github.com/beatrizpeano/vitaliza-grupo-14/pull/9) |

**Correções e limites identificados na revisão**

- A primeira simulação do app usava R$ 0,40 como premissa para push/e-mail. O PR #11 conferiu a seção 03 do enunciado e adotou R$ 0,01 como referência. O app integrado usa a decisão do motor revisado.
- O teste de GenAI usa exemplos locais e respostas simuladas. O custo por token na descrição do PR #9 é uma estimativa. A chamada real à API e o custo medido ficam para validação posterior.

## Luisa · Claude Code (Anthropic), no app desktop

Os 11 commits da Luisa na `main` têm a linha `Co-Authored-By: Claude`. Os trechos são citações literais dos commits, das descrições e respostas nos PRs e das revisões publicadas. Os textos foram redigidos com a IA e só publicados depois da aprovação da Luisa.

| # | Data | Para quê | O que a IA propôs (trecho) | O que o grupo fez | Por quê |
|---|---|---|---|---|---|
| L1 | 12/12/2026 | Primeira versão do modelo de saída (notebook 04, commits `1ba3305` e `8972f2f`) | "treino e teste na coorte de 30/06/2026 [...] resposta = fim da assinatura em jul–set [...] separação 70/30 estratificada"; "Threshold: 0,40 [...] Custo por ação (R$ 30) e reversão (20%) são premissas." | **Descartou o desenho** e refez o notebook (`be38507`) | O enunciado pede a saída "nos 60 dias seguintes ao corte" e avaliação "com separação no tempo". O 0,40 tinha sido escolhido no próprio teste. Pedidos de Milena, Beatriz e Vitor (Anexo A, decisão 5) |
| L2 | 12/12/2026 | Corrigir o calendário de cobrança no fim do mês (revisão do Vitor no PR #5, commit `cc2f1ab`) | "Agora a função fica em `src/calendario.py` e calcula cada cobrança sempre a partir do início, então quem começou no dia 31 volta ao dia 31 depois de fevereiro." | **Manteve**, com `tests/test_calendario.py` (dia 31, dia comum e ano bissexto) | A IA reproduziu os números do Vitor (523 contas erradas em fevereiro e 127 em 30/09) antes de corrigir. Nenhuma conta mudou de lado na regra de 60 dias: o erro era de até 3 dias |
| L3 | 12/12/2026 | Aplicar a campanha de agosto ao modelo (commit `cc2f1ab`) | "**mensal:** reversão de 39% [...] o que leva o corte a **0,50**" | **Mudou** na revisão seguinte | A Beatriz mostrou que quem já tinha desligado a renovação saiu todo, com ou sem cupom. A reversão média não valia para eles (Anexo A, decisão 6) |
| L4 | 12/12/2026 | Política por renovação e por score (commit `a0fa422`) | "a oferta paga ficou só para mensais com a renovação ligada e no terço de maior score", com o motivo "onde o efeito medido foi maior" | **Manteve a regra e mudou o motivo** (PR #11) | Na revisão da Beatriz, o motivo principal passou a ser o orçamento, que não cobre o cupom para todos. A queda maior no terço alto ficou como motivo secundário, porque os intervalos se sobrepõem |
| L5 | 12/12/2026 | Calibração do score (pedido da Milena no PR #5) | "Ajustei uma calibração de Platt na validação e a conferi no teste: o Brier cai de 0,049 para 0,047, e o score médio, de 0,144 para 0,129, contra 0,105 observado." | **Manteve só como diagnóstico**: o lote exporta o score sem calibrar | A política não multiplica o score: ela usa o score para definir o terço alto e o efeito medido na campanha para o valor. O limite ficou registrado no ADR 0007 |
| L6 | 12/12/2026 | Custo de contato da política (commit `a0fa422`) | "Contato de R$ 0,40 (preço do WhatsApp na seção 03, usado como teto: o enunciado não dá o custo de push e e-mail)" | **Descartou** e corrigiu para R$ 0,01 (PR #11) | Estava errado: a seção 03 dá push com "custo desprezível" e e-mail a R$ 0,01. A Beatriz conferiu no enunciado. A reserva dos contatos caiu de R$ 2.443 para R$ 61 |
| L7 | 12/12/2026 | Diagramas C4 e ADRs (PR #6, commits `dd1bf3a` e `6e20c30`) | No diagrama de contexto: "Conselho da Vitaliza [...] Decide os R$ 600 mil do plano de retenção" e "Board deck · Artefato 2 [...] 6 slides para o Conselho" | **Descartou** (`f138706`) | Eram fatos sem fonte no repositório nem no enunciado. Entrou o orçamento de CRM de R$ 40 mil por mês da seção 03 (revisão do Vitor) |
| L8 | 12/12/2026 | ADR 0007 dentro do PR #6 (commit `6e20c30`) | "p* = custo ÷ (reversão × LTV) = 30 ÷ (0,20 × 415) = 0,36"; "Outros algoritmos (random forest, LightGBM): não testados" | **Mudou de lugar**: saiu do PR #6 e foi reescrito no PR #5 (`9ffc2ff`), já no desenho final | A Beatriz e o Vitor mostraram que a `main` ficaria com um desenho que ia mudar |
| L9 | 13/12/2026 | Revisar o motor de decisão (PR #12, no lugar da Milena) | "No lote real, o app e o lote discordam em 885 assinantes em todos os cenários: os 611 do controle e os 274 que receberiam o plano de treino." Também: "usar o teto inteiro de CS no teste é uma decisão, e não uma exigência do enunciado. Uma amostra menor pode bastar." | Publicado como revisão. **A Beatriz manteve o primeiro ponto e mudou o segundo** | O primeiro ponto virou a função `recomendar` (Anexo A, decisão 8). Sobre o CS, a Beatriz manteve os 300 e separou o custo do piloto. A IA conferiu os dois ajustes no lote real antes da aprovação |

**Erros da IA que a Luisa ou o grupo pegaram**

- **L6:** a afirmação de que o enunciado não dava o custo de push e e-mail. A Beatriz pegou o erro na revisão.
- **Nome de arquivo desatualizado:** o C4 citava `src/uplift_agosto.py`, nome de uma versão anterior do PR #7 que mudou antes do merge. A IA não conferiu o nome na `main`, e ele foi corrigido no `7a38f31`.
- **Busca incompleta:** em 13/12, a IA disse à Luisa que os anexos ainda não existiam, porque procurou só na `main`. A Luisa apontou que eles estavam neste PR (#13).

## Milena · ChatGPT (OpenAI)

Minha contribuição concentrou-se em três frentes de desenvolvimento de autoria própria:

- [PR #3 — Receita](https://github.com/beatrizpeano/vitaliza-grupo-14/pull/3): validação independente e reconciliação da receita.
- [PR #7 — Uplift](https://github.com/beatrizpeano/vitaliza-grupo-14/pull/7): análise experimental, significância estatística, LTV e viabilidade econômica das intervenções.
- [PR #10 — Motor de decisão](https://github.com/beatrizpeano/vitaliza-grupo-14/pull/10): otimização orçamentária, reserva integral do cupom, nove testes do motor e 36 cenários financeiros com dados sintéticos.

Complementarmente, participei da revisão metodológica do PR #5 e da revisão da evolução do motor no PR #12, de autoria da Beatriz.

Uso de IA como apoio à programação, auditoria metodológica, inferência causal, análise financeira e otimização. As propostas abaixo são sínteses, exceto os trechos explicitamente identificados como código ou revisão publicada.

| # | Data | Para quê | O que a IA propôs (síntese, salvo código ou revisão citados) | O que o grupo fez | Por quê / evidência |
|---|---|---|---|---|---|
| M1 | 12/12/2026 | Receita independente (#3) | Calcular receita líquida mensal equivalente pelo último pagamento aprovado, anual dividido por 12 e taxas de pagamento | **Manteve como conferência** | R$ 404.391,23 em 14.719 contas; método oficial R$ 405.500,81 em 14.753 contas |
| M2 | 12/12/2026 | Reconciliação (#3) | Comparar valores por conta e investigar divergências | **Manteve o método oficial** após comparação colaborativa | Valores idênticos nas 14.719 contas comuns; diferença de R$ 1.109,59 em 34 contas: 32 em nova tentativa e 2 com estorno pendente |
| M3 | 12/12/2026 | Robustez financeira (#3) | Testar descontos, recusas, duplicatas, pagamentos futuros, estornos, fuso e ciclos antigos | **Manteve** cálculo independente e testes | Arquivos `src/receita_conferencia.py` e `tests/test_receita_conferencia.py`; indicador não equivale a caixa ou lucro |
| M4 | 12/12/2026 | Revisão preditiva (#5) | Horizonte de 60 dias, separação temporal e escolha do limiar fora do teste | **Manteve** no desenho revisado pela Luisa | Corrigir horizonte e viés de avaliação; XGBoost preservado |
| M5 | 12/12/2026 | Experimento randomizado (#7) | Análise por intenção de tratar, comparando intervenções ao controle por plano | **Manteve** | 14.120 participantes; cupom mensal +5,64 p.p. e desafio +3,46 p.p. de retenção |
| M6 | 12/12/2026 | Significância (#7) | Fisher e Bonferroni para múltiplas comparações | **Mudou** após revisão | Seis testes principais separados dos exploratórios; p ajustado cupom 0,000019 e desafio 0,033; família redefinida após revisão, não pré-registrada |
| M7 | 12/12/2026 | Janela experimental (#7) | Testar sensibilidade à inclusão do dia 10/08 | **Manteve** | Resultados consistentes: desafio 3,52 p.p. e cupom 5,57 p.p. na janela alternativa |
| M8 | 12/12/2026 | Segmentação histórica (#7) | Reconstruir características em 09/08 e excluir uso mensal do app contaminado pelo mês incompleto | **Manteve provisoriamente** | 14.074 perfis históricos; quatro variáveis no KMeans, novos separados por regra; correção da origem no #8 |
| M9 | 12/12/2026 | Elegibilidade anual (#7) | Restringir análise anual à renovação na janela experimental | **Manteve** após revisão | 1.225 de 8.341 anuais elegíveis; efeito inconclusivo, não equivale a efeito zero; retirada da projeção financeira anual |
| M10 | 12/12/2026 | LTV de margem (#7) | Estimar LTV por plano a partir de ARPU, custo de servir e churn histórico | **Manteve** como estimativa | LTV mensal R$ 246,62 e anual R$ 620,94; não representa receita ou caixa imediato |
| M11 | 12/12/2026 | Sensibilidade financeira (#7) | Variar LTV e resgate do cupom; excluir ROI baseado apenas no contato | **Mudou** após revisão | Resgate desconhecido; a atratividade do cupom depende do custo efetivo; custos de IA e operação ainda não incluídos nessa etapa |
| M12 | 12/12/2026 | Motor de decisão (#10) | Código: valor=uplift*ltv-custo; otimização inteira com scipy.optimize.milp | **Manteve o princípio e evoluiu no #12** | Maximizar margem incremental sob orçamento de R$ 40 mil, uma ação por cliente e opção de não contatar |
| M13 | 12/12/2026 | Proteção orçamentária (#10) | Separar custo esperado do custo reservado, provisionando integralmente o cupom | **Manteve o princípio** | Evitar ultrapassar orçamento caso o resgate supere a hipótese; excluir ações sem valor incremental positivo |
| M14 | 12/12/2026 | Testes automatizados (#10) | Testar orçamento zero/restrito, elegibilidade, limiar, custo alto de IA, duplicidade e escolha de intervenção | **Manteve** | Nove testes específicos do motor e 13 testes totais aprovados conforme PR; validação sintética |
| M15 | 12/12/2026 | Cenários (#10) | Cruzar três cenários de LTV/efeito, quatro taxas de resgate e três custos de IA | **Testou 36 cenários** | Perfis sintéticos; análise de sensibilidade, não previsão validada sobre o lote real |
| M16 | 12/12/2026 | Integração e calibração (#5) | Revisão publicada: "Modelo treinado e pipeline de pré-processamento para execução pela aplicação." | **Manteve** exportação e avaliou calibração | Solicitação de scores para 14.753 clientes; calibração de Platt avaliada pela Luisa, mantida como diagnóstico |
| M17 | 14/12/2026 | Revisão do motor consolidado (#12) | Separar custo experimental, recuperar sensibilidade de LTV e distinguir margem vitalícia de receita | **Solicitado; pendente de avaliação** | Piloto representa R$ 5.982 de R$ 6.328,20 no cenário base; não anualizar automaticamente o efeito de 52 dias nem assumir eficácia de novos canais |

**Rastreabilidade das entregas autorais**

- PR #3 — commit b45337f9aeccddf9862ea8ad6077bf51ec5c6333.
- PR #7 — commit fccaef8000b24f6f43b42286b6b47e93b0523d0c; scripts reexecutados e resultados consistentes nas duas janelas, conforme descrição do PR.
- PR #10 — commit 906882f8c7b8674deed2184640f88c295c20df80; motor, testes e simulador.
- Revisões complementares: PR #5 e PR #12.

**Erros e limitações da IA identificados**

- A primeira versão do motor aplicava efeitos agregados por plano sem distinguir situação da renovação. O #12 evoluiu a elegibilidade e incorporou controle experimental.
- A primeira análise financeira incluía ROI incompleto; retirado após revisão, pois custo de contato isolado não representa custo total.
- A IA apresentou métricas de modelagem sem evidência de execução; descartadas como evidência. Prevalecem resultados reproduzíveis do repositório.
- Os testes sintéticos não validam a população real. Taxa de resgate, transferibilidade entre canais e recorrência do efeito são hipóteses a validar.
