# Aplicativo Vitaliza

Demonstração local da integração entre risco de saída, evidência de campanha, custo e prévia de mensagem. A tela roda com Python 3.10 e a biblioteca padrão.

## Rodar e testar

`python src/app_vitaliza.py` abre o servidor em **http://127.0.0.1:8765**. Se a porta estiver ocupada, use `--port 8766`.

`python -m unittest discover -s tests -p test_app_vitaliza.py` roda os testes financeiros, do contrato de scores, da API local e da contingência da GenAI. O teste da Responses API simula a resposta e o timeout.

## Evidência e decisão

- O risco em 60 dias e o limiar vêm do mesmo artefato XGBoost. O score serve de critério de elegibilidade. A estimativa econômica usa o efeito incremental observado e o LTV de margem, sem multiplicar o efeito de novo pelo score.
- A tela usa o LTV publicado em [ltv_por_plano.csv](../saidas/uplift/ltv_por_plano.csv) e os efeitos significativos da família principal, no recorte por plano e janela de 10/08, em [efeitos_segmentados.csv](../saidas/uplift/efeitos_segmentados.csv).
- O saldo conservador é o limite inferior do efeito ajustado, multiplicado pelo LTV, menos canal, infraestrutura rateada, GenAI quando selecionada e custo esperado de resgate da oferta. O cupom requer uma hipótese explícita de resgate. A regra exige saldo conservador positivo e orçamento remanescente suficiente. Os anuais aguardam evidência conclusiva. A capacidade é aplicada ao cenário informado, sem reservar contatos nem executar campanhas.
- A campanha mediu os efeitos em push e e-mail. A tela usa os custos de WhatsApp ou atendimento de CS com a hipótese explícita de que o efeito observado se repete. Essa hipótese depende de um piloto no canal escolhido.
- Os quatro casos iniciais são fictícios. O valor de infraestrutura começa em zero para simular execução local e pode ser alterado. O orçamento padrão é o teto mensal de CRM do case. A tela mostra custo por mensagem e estimativa mensal, com premissas editáveis e apenas uma prévia de contato.

## Conectar o XGBoost do PR #5

No checkout do PR #5, execute os notebooks necessários para gerar os segmentos e depois o notebook 04. Com os artefatos salvos, `python src/modelo_saida.py` recria os scores de 30/09. Use apenas o JSON pseudonimizado, sem o parquet com os identificadores ou a chave de correspondência.

No checkout do app, aponte a variável `VITALIZA_SCORES_FILE` para `dados/processados/app_scores_corte_2026-09-30.json` do checkout do modelo. Se os arquivos estiverem em checkouts separados, passe a política do mesmo modelo ao iniciar:

```powershell
$env:VITALIZA_SCORES_FILE = 'C:\caminho\modelo\dados\processados\app_scores_corte_2026-09-30.json'
python src/app_vitaliza.py --politica 'C:\caminho\modelo\saidas\modelo\politica.json'
```

Com os artefatos no próprio checkout, o app encontra `saidas/modelo/politica.json` automaticamente. O nome da política, o corte, o horizonte e os limiares precisam corresponder ao lote. A decisão de oferta usa `elegivel_oferta_paga` do lote. O score mostrado no JSON foi arredondado depois da classificação.

Na simulação da política proposta, o canal é push e e-mail. A comparação mostra o custo esperado e a reserva integral do cupom, usando os efeitos e o resgate padrão do arquivo de política. A recomendação é por perfil, com a reserva comparada ao saldo informado. A alocação do lote e a paridade com o PR #10 serão validadas após a integração do motor.

## Ativar a GenAI opcional

Configure no ambiente do processo `VITALIZA_HABILITAR_GENAI=1`, `OPENAI_API_KEY`, `VITALIZA_OPENAI_MODEL`, `VITALIZA_USD_INPUT_1M`, `VITALIZA_USD_OUTPUT_1M` e `VITALIZA_BRL_USD`. Use as tarifas vigentes do [provedor](https://openai.com/api/pricing/) para o modelo escolhido e o câmbio do cenário. O app calcula BRL por mensagem com 400 tokens de entrada estimados e um limite de 180 tokens de saída. A estimativa mensal multiplica o custo pelo volume. Uma resposta concluída mostra o consumo informado pela API.

O botão **Gerar rascunho com GenAI** é a única ação que pode chamar a API. O pedido inclui o segmento e a mensagem de referência, com `store=false`. O servidor limita chamadas por processo com `VITALIZA_MAX_CHAMADAS` (20 por padrão quando ativado). Em caso de timeout, configuração ausente ou resposta inutilizável, exibe o texto de referência. O limite por processo é para a demonstração. Projeções de infraestrutura compartilhada e controle de gasto da API exigem valores e limites reais.

## Entrega

- [Slide 6 — Riscos e contingências](slide-6-riscos.md).
- A validação final inclui gerar o lote completo, comparar a decisão do app com o motor do PR #10 e fazer uma chamada supervisionada da GenAI com a conta e as tarifas do grupo.
