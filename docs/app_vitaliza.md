# Aplicativo Vitaliza

Demonstração local da integração entre risco de saída, evidência de campanha, custo e prévia de mensagem. A demonstração roda com Python 3.10 e a biblioteca padrão. O motor e a leitura do lote usam as dependências do projeto.

## Rodar e testar

`python src/app_vitaliza.py` abre o servidor em **http://127.0.0.1:8765**. Se a porta estiver ocupada, use `--port 8766`.

`python -m unittest discover -s tests -p test_app_vitaliza.py` roda os testes financeiros, do contrato de scores, da API local e da contingência da GenAI. Os testes simulam respostas dos provedores e falhas de rede.

## Usar o motor e o lote

O app abre em demonstração sem dados locais. Com a visão pseudonimizada do XGBoost, a simulação individual usa `motor_decisao.recomendar` em vez das regras de demonstração. Ela usa push/e-mail, efeitos conservadores e o saldo informado. A infraestrutura rateada e o custo estimado da GenAI entram no custo por contato quando configurados.

Para consultar decisões da campanha, gere os artefatos na mesma cópia do repositório. Com as dependências fixadas em `requirements.txt` e os dados dos notebooks 01 a 03 disponíveis, execute:

```powershell
python src/modelo_saida.py
python src/motor_decisao.py
$env:VITALIZA_SCORES_FILE = 'dados/processados/app_scores_corte_2026-09-30.json'
python src/app_vitaliza.py --decisao 'dados/processados/decisao_corte_2026-09-30.parquet' --chave 'dados/processados/app_chave_corte_2026-09-30.parquet' --variaveis 'dados/processados/app_variaveis_corte_2026-09-30.parquet'
```

Com a política do PR #15, o cenário base reprocessado tem 14.753 perfis, 1.600 mensais no controle, 4.507 mensais tratados, 7 anuais no teste anual que receberiam plano de treino (com 8 no controle; demonstração operacional, sem disparo real até haver protocolo do anual aprovado), 2.082 anuais com a renovação desligada no grupo "não acordar" (exclusão prudencial, sem contato) e zero contatos no piloto de canais. Com o custo de IA medido (PR #18) e o grupo "não acordar" (PR #21), o custo esperado do cenário base é de R$ 47,56 por onda. A interface consulta o lote gravado pelo motor. O XGBoost roda também dentro do app: com `--variaveis`, o servidor carrega o modelo e o pré-processamento salvos em `saidas/modelo/` (`src/app_inferencia.py`) e, a cada consulta, recalcula o score do cliente sobre as variáveis de 30/09. A tela mostra "Score calculado agora pelo XGBoost" e se ele confere com o lote, até a sexta casa. Se não conferir, os arquivos não vêm da mesma exportação: a tela mostra o aviso, orienta a gerar de novo o lote (`python src/modelo_saida.py` e `python src/motor_decisao.py`) e nenhuma mensagem é gerada para essa decisão. O arquivo `app_variaveis_corte_2026-09-30.parquet` é gravado por `python src/modelo_saida.py`, indexado pelo código do app, sem `user_id`, e fica fora do git. Em 17/12/2026, os 14.753 scores recalculados bateram com o lote (diferença máxima de 5 × 10⁻⁷, abaixo do arredondamento de 6 casas). A decisão continua a do motor; o app não treina o modelo nem recalcula variáveis dos dados brutos.

O app encontra a política em `saidas/modelo/politica.json` ou recebe outro caminho via `--politica`. Sem `--decisao` e `--chave`, o JSON de scores ativa apenas a simulação individual. No modo de consulta, os dois arquivos são obrigatórios e o app verifica que correspondem aos perfis. Use artefatos gerados a partir da mesma exportação.

A consulta mantém ação, canal, grupo de controle ou braço de piloto, custo esperado e reserva gravados pelo motor. Os controles de cenário ficam ocultos. O plano de treino do teste anual mostra o efeito desconhecido. O servidor usa a chave somente para relacionar códigos a decisões. Os identificadores ficam fora da tela, das respostas HTTP, do Git e das chamadas à GenAI. Nenhum contato é enviado.

## Demonstrar com GenAI simulada

No PowerShell, antes de iniciar o app, configure:

```powershell
$env:VITALIZA_GENAI_SIMULADA = '1'
```

Na consulta ao lote, use **Gerar rascunho simulado** em um perfil que tenha ação. Na simulação individual, selecione **Demonstrar a GenAI simulada** no cenário e avalie antes de gerar. A tela mostra um exemplo local rotulado como simulado e permite abrir o contexto usado. O briefing traz segmento, descrição, plano, faixa de risco, ação e motivo. Inclui dias até renovação quando a informação está no lote. O modo usa zero chamadas à API, não mede tokens reais e tem prioridade sobre a configuração de uma conta real. Os grupos de controle ficam sem mensagem.

## Demonstrar com Gemini na cota gratuita

No projeto do Vitaliza no Google AI Studio, confira se o faturamento está desativado. Acrescente `GEMINI_API_KEY` ao `.env` local e configure `VITALIZA_GENAI_PROVEDOR=gemini`, `VITALIZA_HABILITAR_GENAI=1` e `VITALIZA_GENAI_SIMULADA=0`. Inicie o app sem `VITALIZA_SCORES_FILE`, `--decisao` ou `--chave`. O provedor usa o Gemini 3.1 Flash-Lite. Com dados do lote, o app volta ao modo simulado para que apenas os perfis fictícios sejam enviados ao Gemini.

Marque a opção de GenAI no cenário e use **Gerar rascunho com GenAI** no perfil fictício **DEMO-01** com o canal WhatsApp. Registre o texto, o modelo e os tokens exibidos, incluindo o raciocínio na contagem de saída. O custo exibido é R$ 0 para o cenário da cota gratuita e deve ser conferido no projeto do Google AI Studio. Para projetar o custo pago na tela, configure `VITALIZA_USD_INPUT_1M=0.25`, `VITALIZA_USD_OUTPUT_1M=1.50` e `VITALIZA_BRL_USD=5.74`. As tarifas de texto do plano padrão foram consultadas em 15/12/2026 e o câmbio de R$ 5,74/US$ é a referência de 11/12/2026 adotada no motor (#18). Com os tokens medidos na chamada do DEMO-01, a conta é (182 × 0,25 + 32 × 1,50) ÷ 1.000.000 × 5,74 = **R$ 0,00053669 por rascunho** (cerca de R$ 0,54 por mil). Essa projeção exclui infraestrutura e depende dos tokens de cada chamada. [Preços do Gemini](https://ai.google.dev/gemini-api/docs/pricing)

Para a banca, abra uma segunda execução com `python src/app_vitaliza.py --demo-modelo --port 8766` sem `VITALIZA_SCORES_FILE` ou Parquets. Esse modo usa a política oficial com os perfis fictícios DEMO-M01 e DEMO-M02, inspirados nos dois perfis mensais do notebook 04. O DEMO-M01 representa o perfil do `CASO-00708` (Adormecidos, mensal, score original de 0,647 e elegível ao cupom), com score fictício de 0,65. O cenário não envia registros do lote. O score fictício é exibido e entra no contexto enviado ao Gemini. Selecione DEMO-M01, Push e e-mail e resgate de 10% para exercitar o cupom. Registre a captura e os tokens devolvidos pela API nessa nova execução. Mantenha a tela do lote real separada e identifique a origem fictícia do score no slide.

## Ativar a API da OpenAI, se necessário

Use [.env.exemplo](../.env.exemplo) como referência para acrescentar as variáveis ao seu `.env` local. As variáveis do processo têm precedência. Defina `VITALIZA_GENAI_PROVEDOR=openai`, ative a API com `VITALIZA_HABILITAR_GENAI=1` e desative o modo simulado. Use as tarifas vigentes do [provedor](https://openai.com/api/pricing/) para o modelo escolhido e o câmbio do cenário. O app calcula BRL por mensagem com 400 tokens de entrada estimados e um limite de 180 tokens de saída. A estimativa mensal multiplica o custo pelo volume. Uma resposta concluída mostra o consumo informado pela API.

O botão **Gerar rascunho com GenAI** é a única ação que pode chamar a API. O pedido usa o briefing e a mensagem de referência, com `store=false`. O contexto usa faixas de risco e campos conhecidos, sem enviar o identificador, o código do caso ou o score bruto. O app usa a mensagem de referência se a resposta acrescentar números, links ou perder condições essenciais do cupom. O servidor limita chamadas por processo com `VITALIZA_MAX_CHAMADAS` (20 por padrão quando ativado). Em caso de timeout, configuração ausente ou resposta inutilizável, exibe o texto de referência. O limite por processo é para a demonstração. Projeções de infraestrutura compartilhada e controle de gasto da API exigem valores e limites reais.

## Entrega

- [Slide 6 — Riscos e contingências](slide-6-riscos.md).
- **Consulta com dados do case.** Em 15/12/2026, o app carregou os 14.753 perfis pseudonimizados do corte de 30/09 e as decisões registradas pelo motor. O `CASO-04954` retornou a ação `desafio`. O app consome os scores que o XGBoost gera antes da abertura, conforme os comandos deste guia.
- **Chamada real ao Gemini.** Em 15/12/2026, o app gerou um rascunho para o perfil fictício `DEMO-01` com `gemini-3.1-flash-lite`. O contexto enviado incluiu o segmento Esporádicos, plano mensal, faixa de risco alta e ação Desafio de treino. A API informou **182 tokens de entrada e 32 de saída**. O app exibiu **R$ 0,00** no cenário de cota gratuita. Para projeções de produção, aplique a tarifa vigente ao consumo medido.
- **Rascunho exibido.** “Que tal retomar seu ritmo com duas metas de treino nesta semana? Acesse o app Vitaliza e escolha a atividade que melhor se adapta à sua rotina.” Nenhum contato foi enviado.
- **Chamada real de cupom com a política do PR #15.** Em 15/12/2026, no modo `--demo-modelo`, o app recomendou **Cupom mensal** para o perfil fictício **DEMO-M01** (Adormecidos, plano mensal, score **0,65** no briefing), com Push e e-mail e hipótese de **10% de resgate**. O app exibiu custo esperado de **R$ 3,60**, reserva integral de **R$ 35,92** e saldo conservador de **R$ 4,69**. O Gemini 3.1 Flash-Lite usou **200 tokens de entrada e 38 de saída**. O app mostrou **R$ 0,00** no cenário gratuito. Pelas tarifas e pelo câmbio de cenário acima, o custo pago projetado é de **R$ 0,00061418 por rascunho**.
- **Rascunho de cupom exibido.** “Sentimos sua falta! Preparamos uma condição especial para o seu retorno: 30% de desconto por três meses no plano mensal. Confira os detalhes no app da Vitaliza.” O texto preservou as três condições comerciais. Nenhum contato foi enviado.
