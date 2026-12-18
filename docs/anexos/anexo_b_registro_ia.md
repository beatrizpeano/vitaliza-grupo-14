# Anexo B · Registro de uso de IA

Grupo 13 · Case Vitaliza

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

**Rastreabilidade:** os commits feitos com o Claude Code têm a linha `Co-Authored-By: Claude` (33 na `main` em 16/12/2026). As linhas do `decisoes.md` feitas com IA dizem "Claude, plano aprovado por Beatriz". Os usos com ChatGPT e Codex são identificados pelos PRs e commits citados em cada seção.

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
| B11 | 14/12/2026 | Revisar o business case (PR #14) | "**As campanhas se pagam. O que não se paga, com a nossa base, é a estrutura do Caminho B** (R$ 330 mil iniciais mais R$ 38 mil por mês de infraestrutura e engenheiro)." | **Manteve:** a Milena mudou a recomendação para implantação enxuta e faseada, sem liberar os R$ 600 mil | A conta foi refeita com o próprio `simulate` do PR: sem os custos fixos do Caminho B, o resultado em 36 meses passa de −R$ 1,56 milhão para +R$ 140 mil |
| B12 | 14/12/2026 | Revisar o business case (PR #14) | "concordo com A × B na mesma base [...] e com não misturar os 14.753 com os 27.901 do case v2. Estamos confirmando com o professor qual base usar." | **Descartou** | A IA tratou os 27.901 como uma versão alternativa da base. Beatriz corrigiu: não existe "versão 2" dos dados, e a base do grupo é a de referência. A aula (registro de 14/12) confirmou que os cerca de 28 mil vinham de um filtro errado (Anexo A, decisão confirmada em aula) |
| B13 | 15/12/2026 | Aumentar o controle do motor (PR #15), a partir do achado da Milena no #14 | "o teste pede cerca de 1.550 por braço para 80% de poder, com teste bilateral a 5%." | **Manteve e ampliou** com as duas sugestões da Milena: poder com braços desiguais e o nome "margem incremental estimada" | O controle passou de 611 para 1.600 e o piloto de canais foi adiado. O poder é de 92% no efeito esperado e de 17% no conservador, um limite que entrou na metodologia |
| B14 | 15–16/12/2026 | Extrair campos dos chamados com o Gemini (PR #16) | Esquema fechado (motivo, intenção de cancelar, tom), amostra de 100 textos para rotular à mão e comparação do modelo com e sem as variáveis (`src/extracao_tickets.py`) | **Mudou** depois da revisão do Vitor: o texto passou a ser mascarado antes do envio, e só a posição no lote vai como id; a extração foi refeita | Acerto de 93% no motivo, contra 61% do atendente. A AUC não muda (0,9272 → 0,9271), então o modelo ficou sem as variáveis. O prompt não foi ajustado depois da conferência |
| B15 | 16/12/2026 | Medir o custo de IA do motor (PR #18) | "(182 × 0,25 + 32 × 1,50) ÷ 1.000.000 × 5,74 = **R$ 0,00054 por mensagem**" | **Manteve:** aprovado pelo Vitor e incorporado à `main` (PR #18) | Substitui a premissa de R$ 0,05. A tarifa foi conferida na página de preços do Gemini, e a chamada de cupom do Vitor (200 e 38 tokens) dá R$ 0,00059, o que sustenta a ordem de grandeza |
| B16 | 16/12/2026 | Revisar as referências do modelo (PR #17) | "O “terço alto” do teste não é o limiar 0,179." | **Validação pendente:** publicado como revisão; aguarda a Luisa | No teste, a política marca 1.837 de 5.511 mensais, exatamente um terço da coorte de julho. O 0,179 é o início do terço alto em 30/09 |
| B17 | 16/12/2026 | Ler os mapas de calor das rotas (PR #19) | Dois caminhos: medidas da rota por cor em todas as imagens ("vermelho menos azul acima de 70") e leitura de 100 mapas pelo Gemini em `variedade_rotas`, `repeticao` e `ambiente`, sem o nome do arquivo | **Manteve os dois**, conferidos contra 30 mapas rotulados à mão pela Beatriz | Contra os rótulos, a IA acertou 77% na variedade e 70% na repetição; os pixels, 67% e 50%. No modelo, os pixels melhoram a AUC na coorte de 31/07 de 0,9264 para 0,9278 (4 de 5 dobras). A IA devolveu "imagem 1" em vez de "1" como id, e o script passou a aceitar os dois |

**Erros da IA que o grupo pegou**

- **B5:** a afirmação "no anual a reversão é zero" estava errada, e o Vitor a corrigiu na revisão.
- **Revisão de uma versão antiga:** uma revisão do PR #7 redigida com a IA foi publicada 28 segundos depois de um commit novo da Milena e comentava a versão anterior. Beatriz conferiu a versão nova antes de aprovar.
- **Texto do motor:** na primeira versão do ajuste do motor, a IA descreveu os braços do piloto como "do mesmo tamanho", mas eles são de 300, 1.500 e 1.800. O texto foi corrigido antes do commit.
- **"Case v2" (B12):** a IA tratou a base de cerca de 28 mil como uma versão alternativa dos dados e propôs perguntar ao professor qual usar. Beatriz corrigiu, e a aula confirmou o erro de filtro.
- **Privacidade na extração (B14):** a primeira versão mandava o texto e o hash dele à API, sem máscara. O Vitor apontou o problema na revisão. Nenhum texto tinha dado pessoal (varredura em `saidas/extracao/privacidade.csv`), mas a barreira só entrou depois.
- **Comentário publicado sem conferência do texto:** em 14/12, um comentário no #14 foi publicado sem que Beatriz visse o texto antes. O texto foi mostrado logo depois, e o conteúdo estava de acordo.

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
| V10 | 15–16/12/2026 | Validar o custo de GenAI usado pelo motor | Projetar o custo pela tarifa paga a partir dos tokens medidos no teste real e conferir se a troca da premissa se refletia nas saídas | **Manteve** o consumo medido como referência para a projeção | O desafio ficou em cerca de R$ 0,00054 por rascunho e o cupom em R$ 0,00061, ao câmbio de R$ 5,74. Na revisão do PR #18, 36 testes passaram e os três CSVs publicados foram reproduzidos para o lote de 14.753 assinantes. [Revisão do PR #18](https://github.com/beatrizpeano/vitaliza-grupo-14/pull/18#pullrequestreview-6363116499) |
| V11 | 16/12/2026 | Fazer a segunda rotulagem humana de 30 mapas de calor | Explicar a rubrica de variedade de rotas, repetição e ambiente e conferir o formato do CSV | **Manteve** a classificação visual feita por Vitor, de forma independente e sem consultar os rótulos de Beatriz | A concordância observada foi de 86,67% em variedade de rotas, 43,33% em repetição e 93,33% em ambiente. A repetição teve a menor concordância (κ = 0,213). O repositório registra os resultados agregados. [PR #19](https://github.com/beatrizpeano/vitaliza-grupo-14/pull/19) |
| V12 | 17/12/2026 | Conferir o app com o lote regenerado | Comparar a decisão exibida no app com a saída do motor para um caso sem contato e um do tratamento anual | **Manteve** a consulta da decisão do lote em modo demonstração | O app carregou 14.753 perfis. O `CASO-00025` ficou em “não acordar”, sem contato ou rascunho. O `CASO-00737` exibiu plano de treino por push/e-mail, sem disparo real. [Revisão do PR #17](https://github.com/beatrizpeano/vitaliza-grupo-14/pull/17#pullrequestreview-6401580112) |

**Correções e limites identificados na revisão**

- A primeira simulação do app usava R$ 0,40 como premissa para push/e-mail. O PR #11 conferiu a seção 03 do enunciado e adotou R$ 0,01 como referência. O app integrado usa a decisão do motor revisado.
- O Gemini foi acionado de fato com os perfis fictícios de demonstração. Na consulta ao lote do case, a geração ficou em modo simulado. As chamadas reais mediram os tokens e exibiram R$ 0,00 no cenário gratuito. Os valores usados no motor projetam o custo pela tarifa paga.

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

Minha contribuição concentrou-se em quatro frentes de desenvolvimento de autoria própria:

- [PR #3 — Receita](https://github.com/beatrizpeano/vitaliza-grupo-14/pull/3): validação independente e reconciliação da receita.
- [PR #7 — Uplift](https://github.com/beatrizpeano/vitaliza-grupo-14/pull/7): análise experimental, significância estatística, LTV e viabilidade econômica das intervenções.
- [PR #10 — Motor de decisão](https://github.com/beatrizpeano/vitaliza-grupo-14/pull/10): otimização orçamentária, reserva integral do cupom, nove testes do motor e 36 cenários financeiros com dados sintéticos.

- [PR #14 — Business case](https://github.com/beatrizpeano/vitaliza-grupo-14/pull/14): projeção financeira incremental, VPL, payback, 81 sensibilidades e 11 testes.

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

| M18 | 14/12/2026 | Business case (#14) | Separar margem vitalícia de fluxo mensal, modelar sobrevivência e maturação de 60 dias | **Implementado; aguardando revisão** | 12 projeções de 6 a 36 meses; nenhum dos três cenários principais atinge payback em 36 meses |
| M19 | 14/12/2026 | Sensibilidade e validação (#14) | Variar transferência do efeito, churn, renovação da base e custo de IA; testar reconciliação, orçamento e payback | **Implementado; aguardando revisão** | 81 combinações e 11 testes unittest executados no Mac com sucesso; premissas econômicas não validadas |
| M20 | 14/12/2026 | Recomendação de investimento (#14) | Implantação modular condicionada à evidência incremental | **Proposta em revisão** | Cenário base em 12 meses: margem R$ 38.389 e resultado líquido negativo de R$ 761.674, condicionado às premissas de custo e escala |
| M21 | 14/12/2026 | Revisão do app (#9) | Exigir chamada real à API, inferência reproduzível, personalização comportamental e reserva integral | **Alterações solicitadas** | Rubrica de integração preditivo-generativa vale 40% da trilha de tecnologia; revisão 6333809930 |

**Rastreabilidade das entregas autorais**

- PR #3 — commit b45337f9aeccddf9862ea8ad6077bf51ec5c6333.
- PR #7 — commit fccaef8000b24f6f43b42286b6b47e93b0523d0c; scripts reexecutados e resultados consistentes nas duas janelas, conforme descrição do PR.
- PR #10 — commit 906882f8c7b8674deed2184640f88c295c20df80; motor, testes e simulador.
- PR #14 — commit fd7ad4348f37b29227bfa5eea5f8ffe05d8eab15; aberto, aguardando revisão.
- Revisões complementares: PR #5, #8, #9 e #12.

**Erros e limitações da IA identificados**

- A primeira versão do motor aplicava efeitos agregados por plano sem distinguir situação da renovação. O #12 evoluiu a elegibilidade e incorporou controle experimental.
- A primeira análise financeira incluía ROI incompleto; retirado após revisão, pois custo de contato isolado não representa custo total.
- A IA apresentou métricas de modelagem sem evidência de execução; descartadas como evidência. Prevalecem resultados reproduzíveis do repositório.
- Os testes sintéticos não validam a população real. Taxa de resgate, transferibilidade entre canais e recorrência do efeito são hipóteses a validar.

### Complemento de autoria — 14/12/2026: revisão crítica, V2–V4 e preparação do Conselho

Todos os registros abaixo referem-se ao uso do ChatGPT como apoio. Implementação e publicação foram realizadas pela Milena no ambiente local, com revisão dos colegas. Propostas ainda não aprovadas coletivamente são identificadas como tais.

| Registro | Finalidade | Proposta da IA | Decisão / evidência |
|---|---|---|---|
| M22 | Responder à revisão da Beatriz | Substituir recomendação de implantação integral por validação enxuta condicionada | **Mudou**: V2 compara estrutura integral e enxuta; base integral perde R$754 mil em 12 meses. Commit d9fb47d. |
| M23 | Rastreabilidade econômica | Ler parâmetros dos CSVs do motor e LTV, em vez de duplicar constantes | **Implementou** na V2; separou piloto de canais não recorrente de custos recorrentes. |
| M24 | Governança de capital | Separar teto CRM R$40 mil do envelope de investimento R$600 mil | **Manteve com ressalva**: V1 testa teto global; V2–V4 não automatizam esse teto, e envelope aguarda alinhamento. |
| M25 | Recorrência e maturação | Repor elegíveis em ondas bimestrais, evitar dupla contagem, reconhecer margem após 60 dias | **Implementou**; reposição de 25% e calendário são hipóteses, não observações. |
| M26 | Cenários comparáveis | Variar apenas reversão, mantendo demais parâmetros constantes | **Implementou** V3, commit 461ec7e; 1,26%, 4,05% e 6,84%; último é sensibilidade hipotética. |
| M27 | Corrigir diagnóstico | Confrontar roteiro do Conselho com enunciado oficial | **Corrigiu** base para 14.753 e CAC R$118; commit bf66d0d. Valores CFO e envelope não foram automaticamente descartados. |
| M28 | Dimensionamento causal | Aumentar controle e adiar teste de canais caros | **Implementou como proposta V4**, ba6eb31: 1.600 controles, 4.507 tratados mensais, sem cupom; 274 tratados e 274 controles anuais. |
| M29 | Escolha da intervenção | Priorizar desafio, evitar cupom quando resgate incerto compromete margem | **Manteve na V4 proposta**; não implica que cupom nunca seja rentável. |
| M30 | Viabilidade do piloto | Avaliar VPL, ROI, payback e custo fixo máximo | **Implementou**: V4 base ROI 4,1%, VPL -R$812 em 12 meses; VPL R$29.539 em 24 meses; custo fixo máximo nominal aproximadamente R$1.095/mês em 12 meses. R$15 mil iniciais e R$1 mil/mês são hipóteses. |
| M31 | Impacto estratégico | Traduzir retenções incrementais em churn global ilustrativo | **Analisou**: primeira onda base ~137 retenções, churn mensal equivalente ~6,10% sob hipótese de coorte estável; não é previsão observada. |
| M32 | Eficiência de aquisição | Estimar LTV/CAC por plano | **Analisou**: mensal 2,09x, anual 5,26x, ponderado 3,91x; LTV de margem histórico, não coorte de aquisição. |
| M33 | Comparação A/B | Questionar alcance da intervenção reativa diante de cancelamentos nas lojas | **Manteve como objeção estratégica**: 67% dos encerramentos históricos via lojas; não prova superioridade causal de B. |
| M34 | Personalização | Criar playbook de hipóteses, mensagens e métricas por persona | **Documentou** cinco perfis; efeito por persona ainda não demonstrado. |
| M35 | Matriz risco × valor | Cruzar churn histórico e ARPU líquido com decisões V4 | **Publicou** matriz_personas_v4.csv; 14.753 reconciliados; ARPU é proxy, não LTV individual. |
| M36 | Poder estatístico | Recalcular para braços desiguais | **Publicou** poder_piloto_v4.csv: 93,49% aproximado para efeito 3,0375 pp, alfa 5%; não garante detectar cenário conservador. |
| M37 | Integração | Exportar lote individual para app e agregados para auditoria | **Publicou** c23e337; segmentos_v4.csv e alocacao_v4.csv. Lote individual permanece local; integração ainda pendente. |
| M38 | Testes e reprodução | Ampliar testes financeiros e reconciliar fluxos | **Implementou** 28 testes reportados na execução V4; auditoria_v4.csv confirma 12/12 projeções com erro inferior a R$0,01. |
| M39 | Evidência financeira | Gerar planilha com fórmulas abertas | **Publicou** docs/Vitaliza_ROI_V4.xlsx; recálculo independente ainda pendente. |
| M40 | Riscos e gatilhos | Quantificar perdas e condicionar expansão a evidência causal e VPL | **Documentou** perda conservadora R$18,6 mil em 12 meses; +R$500/mês reduz resultado em R$6 mil/ano; proteger controle no CRM. |
| M41 | Narrativa executiva | Organizar seis slides em diagnóstico, personas, alternativas, recomendação, retorno e riscos | **Preparou proposta de narrativa**; deck final e evidências visuais ainda pendentes. |
| M42 | Auditoria de rubricas | Confrontar entregas com guia e roteiro do professor | **Identificou lacunas**: API real, extração GenAI e ablação, três clientes, evidências de notebook, cinco versus 3–4 personas. Não tratou pendências como concluídas. |
| M43 | Revisão tecnológica | Avaliar integração, briefing, reserva de cupom e fallback do app | **Revisou** PR #9; aprovação posterior registrada, API real ainda pendente de esclarecimento e validação. |
| M44 | Controle de qualidade da IA | Descartar afirmações não reproduzidas e separar evidência de hipótese | **Manteve** CSVs e testes como fonte; corrigiu estimativa inicial de poder que ignorava braços desiguais. Não atribuir à IA execução local ou aprovação coletiva. |

**Fontes e rastreabilidade:** PR #14 (V2 d9fb47d, V3 461ec7e, correção bf66d0d, V4 ba6eb31, exportação c23e337), arquivos docs/business_case_retencao.md, docs/Vitaliza_ROI_V4.xlsx e saidas/business_case/; revisão do PR #9 e comentários do PR #14. Solicito incorporar este complemento em substituição ao anterior M22–M29. Os registros M1–M21 permanecem como histórico, inclusive a revisão inicial do app posteriormente aprovada.


### Complemento final — 14/12/2026 (ChatGPT)

| Registro | Finalidade | Proposta da IA (síntese) | Decisão / evidência |
|---|---|---|---|
| M45 | Validar planilha | Recalcular fórmulas com LibreOffice e comparar 60 indicadores aos CSVs | Mantido: procedimento executado localmente e workbook atualizado no commit 53ca26d; não houve auditoria externa. |
| M46 | Evidência individual | Selecionar casos acima/abaixo do corte e controle | Mantido: quatro IDs do dataset sintético em saidas/business_case/casos_demonstracao_v4.csv, commit 1eb504b. Corte de 0,179342 refere-se a ofertas pagas, não a todo contato. |
| M47 | Integração | Testar app do PR #9 com lote V4 em branch temporária | Executado localmente; usuária confirmou quatro decisões validadas, controle preservado e mensagem simulada exibida. Merge temporário abortado; nenhum PR alterado. API real e inferência online não comprovadas. |
| M48 | Board Deck | Estruturar seis slides executivos e anexos com fontes e cenários V4 | Material preliminar produzido com apoio de IA e disponibilizado para revisão coletiva. V4, custos hipotéticos e recomendação ainda dependem de alinhamento. |
| M49 | Auditoria acadêmica | Conferir roteiro Fabio e guia do módulo | Mantido: identificadas pendências de referências de notebook, histórico de personas e threshold, evidência da API real e confirmação das premissas divergentes do case. Não inventar evidências. |

Bia, favor incorporar M45–M49 junto ao complemento M22–M44 já registrado acima. São registros de uso de IA, não aprovação do próprio PR nem alteração da política coletiva.


### Complemento final — 15/12/2026 (ChatGPT)

| Registro | Finalidade | Proposta da IA (síntese) | Decisão / evidência |
|---|---|---|---|
| M50 | Revisão do motor #15 | Validar poder nos dois braços e distinguir margem de receita | Ajustes incorporados pela Beatriz; revisão aprovada. |
| M51 | Política única | Substituir piloto de canais por teste de desafio com controle ampliado | #15 incorporado à main: 4.507 tratados mensais, 1.600 controles, 274 tratados e 274 controles anuais; sem cupom no cenário base. |
| M52 | Poder estatístico | Usar cálculo oficial do motor em lugar da aproximação V4 | 91,89% no cenário base e 17,39% no conservador; substitui estimativa M36. |
| M53 | Consolidação financeira | Unificar scripts e consumir a política oficial | Implementado em src/business_case.py, PR #14, commit 460c9b4; elimina motor paralelo. |
| M54 | Reconciliação | Comparar 60 indicadores de margem, custo, resultado, ROI e VPL | Execução local confirmou equivalência com V4. |
| M55 | Planilha final | Consolidar fórmulas em docs/Vitaliza_ROI.xlsx e recalcular com LibreOffice | 60 indicadores conferidos contra CSVs; substitui workbook V4. |
| M56 | Dependências e testes | Fixar openpyxl 3.1.5, consolidar testes e verificar dependências | 49 testes passaram no ambiente local; pip check e diff check sem erros. |
| M57 | Documentação e recomendação | Consolidar premissas, cenários, riscos e decisão de investimento | Base 12 meses: resultado R$1.137, ROI 4,1%, VPL -R$812; recomendação de piloto enxuto condicionado, não liberação integral de R$600 mil. |
| M58 | Publicação | Remover versões redundantes e publicar entrega consolidada | PR #14, commit 460c9b4576f9d3aecfc59bfa4f5bf4b7f5786835; revisão solicitada à Beatriz. |
| M59 | Revisão do modelo #17 | Distinguir elegibilidade, cobertura potencial, threshold, controle, teste anual e limites causais | Alterações solicitadas na revisão 6362558840; notebook não reexecutado nesta revisão. |
| M60 | Revisão do app #9 | Validar motor #15, integração real preditivo-generativa, reserva integral e custo de produção | Alterações solicitadas na revisão 6362566869; chamada Gemini reportada pelo Vitor, não reexecutada pela Milena. |

Solicito incorporar M18–M60 ao Anexo B, mantendo M1–M17 e identificando versões anteriores como histórico. M48 refere-se à preparação preliminar da narrativa; não constitui comprovação de um deck final entregue. As decisões finais de política e os resultados financeiros consolidados prevalecem sobre as versões anteriores.


### Complemento de autoria — 16–17/12/2026 (ChatGPT)

| Registro | Finalidade | Apoio da IA e decisão / evidência |
|---|---|---|
| M61 | Custo GenAI | Atualizar premissa de custo unitário para R$0,000537 (estimativa tarifada, não cobrança efetiva); commit 59253fa9b6b104a325609dded257f91e370bb1ec. |
| M62 | Sleeping dogs #21 | Revisar exclusão preventiva de 2.082 anuais, distinguir evidência exploratória de causalidade e dimensionar piloto anual; aprovação 6370409497. |
| M63 | Business case #14 | Merge 39301dd3522ee83e82009d611614616dd94a6247 em 16/12; sincronização coletiva com #21. Base 12m: resultado R$1.615,47, ROI 5,96%, VPL -R$367,95; 24m VPL R$30.270,92. Substitui valores históricos M57. |
| M64 | Texto #16 | Revisar rotulagem independente, concordância, mascaramento e ablação; revisão 6368322011. Sem ganho preditivo material; uso em personalização é hipótese. PR integrado. |
| M65 | Modelo #17 | Conferir distinção entre limiar de oferta paga e elegibilidade, precisão/recall e cobertura potencial. PR ainda aberto na consulta de 17/12; não declarar merge. |
| M66 | Heatmaps #19 | Revisar incerteza amostral, comparação pareada e privacidade; aprovação 6370408959. Ganho exploratório de pixels não atribuído à GenAI. PR integrado. |
| M67 | Personas #20 | Revisar datas, denominadores, matriz valor-risco e alinhamento com #21; revisão 6370410060. PR integrado. |
| M68 | Motor integrado | Execução local confirmada no commit ac4c9644287b35980749d6c9c3662fa1b99c6ebb: 14.753 ativos, 4.507 tratados mensais, 1.600 controles, 7/8 anuais, 2.082 não acordar; custo por onda R$47,56 e margem vitalícia incremental estimada R$45.061,12 antes do custo. Não equivale a ROI do projeto. |
| M69 | Evidências app | CASO-00708: score 64,72%, desafio, mensagem simulada; DEMO-M01: perfil fictício, score 65%, cupom, Gemini real reportado com 200 tokens de entrada e 38 de saída, custo efetivo zero na faixa gratuita. Evidências complementares, não mesma inferência online nem chamada real com ID do lote. |
| M70 | Board Deck | Consolidação da narrativa de seis slides e evidências técnicas com apoio de IA; arquivo final preparado para validação coletiva, não submissão comprovada. |
| M71 | Homologação | README e status dos PRs conferidos em 17/12; execução integral da versão atual, notebooks, testes e reprodução das extrações ainda pendentes. Não registrar aprovação de testes antes de execução. |



### M72–M75 — Homologação local de 17/12
- M72: commit 8bbf7b8c96224d775649f8060714b81219cd91fe, Python 3.12.16, dependências diretas conferidas; pip check sem conflitos, 104 testes aprovados e quatro notebooks executados.
- M73: retreinamento alterou limiar de 0,1793417186 para 0,1807889044 e piloto anual de 7/8 para 5/5; Execução fora do ambiente oficial Python 3.10, com dependências fixadas em requirements.txt (ADR 0010). Causa não isolada; artefatos oficiais preservados. Patch local preservado; não substituir artefatos oficiais.
- M74: inferência com modelo oficial restaurado, motor e business case reproduzidos; git diff de saidas/decisao e saidas/business_case vazio. 14.753 ativos, 4.507 tratados mensais, 1.600 controles, 7/8 anuais, 2.082 não acordar, ROI 5,96%, payback 12 meses.
- M75: personas e medidas de pixels regeneradas; tamanhos e risco coincidem. Ausência de dados/processados/extracao e de rotulagens/respostas Gemini em imagens (apenas medidas_mapas.csv presente) impede reprodução independente das avaliações de IA; preservar CSV oficial. Homologação parcial, não declarar reprodução integral do treinamento ou extrações. Evidências: capturas do terminal de 17/12. Atualiza M71.

### Complemento de fechamento — 17/12/2026

- M76 — Auditoria de autoria: busca por autor, revisor e comentarista nos dois perfis, consolidando cinco PRs próprios e 14 PRs distintos revisados. Não equivale à contagem de commits ou de revisões individuais.
- M77 — Publicação no Drive: plano de intervenção, Board Deck, evidências do aplicativo, anexos A e B, documentação do aplicativo, business case e referências do modelo. Planilha Excel oficial publicada no Drive e conferida na pasta Negócios.
- M78 — PR #17: merge confirmado no commit b8f72c3ae239cc9fddde8f32983d75d551bbc5ec. Atualiza o status histórico M65. A ressalva causal e a ausência de registro da aula de 26/11 permanecem.

Evidência adicional de revisão M78: commit b01c69c422e8095c398809907e4337e29030d902 registra explicitamente a revisão de Milena sobre falsos positivos e limites causais.

### Índice complementar de evidências de autoria e revisão

Os links abaixo documentam incorporações de revisões e registros por outros integrantes; não são contabilizados como commits próprios nem como novos registros M. A busca por menções não substitui auditoria exaustiva de autoria.

- [63c58c8](https://github.com/beatrizpeano/vitaliza-grupo-14/commit/63c58c8b49449e379bc116f05112d07ecf20e1e0) — Seção da Milena no Anexo B e crédito ao #10 na decisão 8.
- [aea919f](https://github.com/beatrizpeano/vitaliza-grupo-14/commit/aea919f77095f5925dd5ffa55fc7677b4d2bbbc8) — Extração: ressalvas da revisão final da Milena.
- [b01c69c](https://github.com/beatrizpeano/vitaliza-grupo-14/commit/b01c69c422e8095c398809907e4337e29030d902) — Referências do modelo: falsos positivos sem afirmar o contrafactual.
- [5b9a08f](https://github.com/beatrizpeano/vitaliza-grupo-14/commit/5b9a08f847b06ad937591442b1c1124675f68802) — Personas: exclusão prudencial e teste do anual sem disparo real.
- [b45337f](https://github.com/beatrizpeano/vitaliza-grupo-14/commit/b45337f9aeccddf9862ea8ad6077bf51ec5c6333) — Ajustes pedidos na revisão do PR #3.
- [be38507](https://github.com/beatrizpeano/vitaliza-grupo-14/commit/be38507ffa369ce1fda920d2b64305f877cb703c) — Modelo de saída em 60 dias com separação no tempo.
- [7df50ee](https://github.com/beatrizpeano/vitaliza-grupo-14/commit/7df50ee0e345863929aae7b7319e5604d3f1ef0a) — Correções da revisão da Milena no relatório de segmentação.
- [b8c0de7](https://github.com/beatrizpeano/vitaliza-grupo-14/commit/b8c0de7234a18ebb8ffbd11b1b552670b65d26dd) — Documentação: app como foi feito, ordem de execução e política vigente.
- [9640321](https://github.com/beatrizpeano/vitaliza-grupo-14/commit/9640321c1e5caf0ff55718adba984a0fc3425910) — "Não acordar" como exclusão prudencial; teste do anual sem disparo real.
- [a0b5b04](https://github.com/beatrizpeano/vitaliza-grupo-14/commit/a0b5b0436907a4dd99604cf2cb26868c9b7b6fe8) — Personas sincronizadas com o #21 e ajustes da revisão da Milena.
- [923ecd1](https://github.com/beatrizpeano/vitaliza-grupo-14/commit/923ecd18be2eb289775a64c530605d55de8e4b48) — Anexos com a evolução do motor, a base confirmada em aula e os registros novos.
- [8f71583](https://github.com/beatrizpeano/vitaliza-grupo-14/commit/8f7158308b94d2727e52d39d8dfbfe843d5ea67d) — Atualiza a branch com a main (PR #2) e separa os dois cálculos de receita.
- [836640e](https://github.com/beatrizpeano/vitaliza-grupo-14/commit/836640e3a1e487638b2742946711cfa71e3eec9b) — Referências do modelo: elegíveis e tratados, terço alto do teste e casos pelo código do app.
