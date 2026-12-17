# Projeto Vitaliza · grupo 14

MBA em Inteligência Artificial e Dados para Negócios — Inteli.

**Objetivo:** entender quem são os assinantes pagos da Vitaliza, prever quem vai sair nos 60 dias seguintes ao corte e decidir quem contatar, com qual ação e qual mensagem, dentro do orçamento. A entrega final tem dois artefatos: o **Plano de Intervenção de Risco** (deck de Negócios) e o **aplicativo web preditivo-generativo** (Tecnologia), que mostra o risco e a ação de cada cliente e redige a mensagem com GenAI: o XGBoost é treinado no notebook 04 e salvo em `saidas/modelo/`; o app carrega esse modelo e recalcula o score do cliente a cada consulta, sobre as variáveis do corte (`--variaveis`), e confere com o lote, cuja decisão vem do motor. Com o lote real (pseudonimizado), a mensagem usa a GenAI simulada, para que nenhum dado de cliente vá à API; a chamada real ao Gemini foi validada com perfis fictícios. Nenhum contato é enviado.

Data de corte: **30/09/2026**. Base: 14.753 assinantes pagantes ativos. O modelo de saída usa coortes de fim de mês com separação no tempo (treino jan–mar, validação 31/05, teste 31/07).

## Por onde começar

| Ordem | Arquivo | Finalidade |
|---|---|---|
| 1 | [Contagem e medição da base](notebooks/01_contar_e_medir_a_base.ipynb) | Limpeza, definição de assinante ativo e conferência dos indicadores do case. |
| 2 | [Análise exploratória](notebooks/02_eda.ipynb) | Construção das variáveis por assinante, exploração de comportamento e comparação histórica com saída. |
| 3 | [Segmentação](notebooks/03_segmentacao.ipynb) | Separação dos Recém-chegados por tempo de assinatura, K-means dos demais, caracterização e testes de sensibilidade. |
| 4 | [Modelo de saída](notebooks/04_modelo_saida.ipynb) | Chance de sair em 60 dias, com separação no tempo (treino jan–mar, validação mai, teste jul): quatro modelos comparados, efeito da campanha de agosto por situação da renovação e por score, política de intervenção, score dos ativos em 30/09 e quatro clientes reais para o Slide 4. |
| 5 | [Motor de decisão](src/motor_decisao.py) | Quem contatar, com qual ação e canal, com grupo de controle sorteado, grupo "não acordar" e orçamento de R$ 40 mil; cenários em `saidas/decisao/`. |
| 6 | [Aplicativo web](docs/app_vitaliza.md) | Consulta o lote do motor e simula um cliente. A mensagem usa o Gemini com perfis fictícios e a GenAI simulada com o lote real; nada é enviado. |
| 7 | [Business case](docs/business_case_retencao.md) e [planilha de ROI](docs/Vitaliza_ROI.xlsx) | Custos, retorno, VPL e sensibilidade da retenção, a partir do motor oficial. |
| 8 | [Evolução das personas](docs/evolucao_personas.md) | Do Artefato 1 à versão final, com a tabela Valor × Risco do Slide 2. |
| 9 | [Metodologia](docs/metodologia.md) | Método, resultados e limites de cada etapa, incluindo a extração com IA dos chamados e dos mapas de calor. |
| 10 | [Anexo A · Diário de decisões](docs/anexos/anexo_a_diario_decisoes.md) e [Anexo B · Registro de uso de IA](docs/anexos/anexo_b_registro_ia.md) | Decisões do grupo e usos de IA ao longo do projeto. |
| 11 | [Relatório executivo](saidas/relatorio_executivo_vitaliza.pdf) e [relatório técnico de segmentação](saidas/relatorio_segmentacao_vitaliza.docx) | Retrato dos assinantes da entrega parcial, atualizado com os segmentos e a receita por cobrança efetiva. |

O notebook 02 contém a EDA. O notebook 04 depende das saídas dos três anteriores; o motor, o app e o business case dependem do notebook 04.

## Estrutura do projeto

| Pasta ou arquivo | Conteúdo |
|---|---|
| [docs/](docs/) | Enunciado e dicionário de dados do case, metodologia, business case, guia do app, contrato de scores e evolução das personas. |
| [docs/anexos/](docs/anexos/) | Anexo A (diário de decisões) e Anexo B (registro de uso de IA). |
| [docs/arquitetura/](docs/arquitetura/) | Diagramas C4 (contexto, contêineres e componentes) e fluxogramas do pipeline. |
| [docs/adr/](docs/adr/README.md) | Registros de decisão de arquitetura (ADRs), um por componente. |
| [docs/referencias_modelo.md](docs/referencias_modelo.md) | Onde está no notebook 04 cada número do modelo usado no deck, a história do threshold e onde o modelo erra. |
| `dados/brutos/` | Arquivos originais do data room, mantidos sem alterações. |
| `dados/processados/` | Tabelas intermediárias geradas pelos notebooks. |
| [notebooks/](notebooks/) | Etapas de análise, na ordem indicada acima. |
| [src/features.py](src/features.py) | Construção das variáveis por assinante. |
| [src/graficos.py](src/graficos.py) | Funções de visualização. |
| [src/modelo_saida.py](src/modelo_saida.py) | Coortes, pré-processamento, modelo salvo e lote de scores do modelo de saída ([contrato](docs/contrato_scores.md)). |
| [src/motor_decisao.py](src/motor_decisao.py) | Motor de decisão: quem contatar, com qual ação e canal, dentro do orçamento e dos tetos do CRM; cenários de ROI. |
| `src/app_*.py`, [src/vitaliza_web/](src/vitaliza_web/) | Aplicativo web: servidor local, leitura do lote, motor e GenAI (Gemini ou modo simulado). Guia em [docs/app_vitaliza.md](docs/app_vitaliza.md). |
| [src/business_case.py](src/business_case.py) | Business case e planilha `docs/Vitaliza_ROI.xlsx`, a partir dos cenários do motor. |
| [src/extracao_tickets.py](src/extracao_tickets.py) | Extração com IA generativa (Gemini) dos chamados de suporte: amostra rotulada à mão, acerto, custo e modelo com e sem as variáveis extraídas. |
| [src/extracao_imagens.py](src/extracao_imagens.py) | Mapas de calor das rotas: medidas por contagem de pixels, leitura de uma amostra com IA (Gemini) e modelo com e sem as variáveis na coorte de 31/07. |
| [src/personas_evolucao.py](src/personas_evolucao.py) | Evolução das personas do Artefato 1 à versão final e tabela do Slide 2 (Valor × Risco); texto em [docs/evolucao_personas.md](docs/evolucao_personas.md). |
| [src/inventario.py](src/inventario.py) | Inventário das bases originais. |
| [src/relatorio_segmentacao.py](src/relatorio_segmentacao.py) | Geração do relatório técnico a partir das saídas dos notebooks. |
| [saidas/eda/](saidas/eda/) | Gráficos e tabelas da exploração. |
| [saidas/segmentacao/](saidas/segmentacao/) | Perfis, indicadores e gráficos dos segmentos. |
| [saidas/modelo/](saidas/modelo/) | Modelo de saída: métricas, efeitos da campanha, política e clientes (`resumo_modelo.json`), modelo e pré-processamento salvos, gráficos. |
| [saidas/decisao/](saidas/decisao/) | Cenários do motor de decisão (conservador, base e otimista) e resumos agregados, sem dados individuais. |
| [saidas/business_case/](saidas/business_case/) | Cenários, fluxo mensal e piloto do business case. |
| [saidas/uplift/](saidas/uplift/) | Efeitos da campanha de agosto e LTV por plano. |
| `saidas/extracao/` | Acerto da extração contra os rótulos à mão, custo, concordância com o atendente e comparação de modelos (gerada depois da rotulagem e da chamada à API). |
| `saidas/imagens/` | Resumo das medidas de pixel, concordância entre IA e pixels, acerto, custo e comparação de modelos, sem dados individuais. |
| [decisoes.md](decisoes.md) | Registro das decisões de tratamento e análise. |
| [AGENTS.md](AGENTS.md) | Orientações de trabalho para o grupo e assistentes de IA. |

## Como reproduzir

Os notebooks registram Python 3.10.8. Use Python 3.10 e execute os comandos a partir da raiz do repositório.

1. Clone o repositório com acesso autorizado e entre na pasta do projeto.
2. Crie `dados/brutos/` e coloque nela os arquivos CSV e `atividades.parquet` do data room, diretamente nessa pasta, sem renomear ou alterar os originais. Organize os heatmaps recebidos em `dados/brutos/heatmaps_90d/`, separados por data. Os dados não são versionados no Git.
3. Crie e ative um ambiente virtual:

```bash
python -m venv .venv
```

Windows (PowerShell):

```powershell
.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

4. Instale as dependências e abra o JupyterLab:

```bash
python -m pip install -r requirements.txt
python -m jupyterlab
```

5. Execute todas as células dos notebooks 01, 02, 03 e 04, nessa ordem, usando o ambiente virtual. O notebook 02 gera as features consumidas pelo 03 e pelo 04.
6. Na raiz do projeto, rode os scripts nesta ordem:

```bash
python src/relatorio_segmentacao.py
python src/relatorio_executivo.py
python src/segmentacao_historica.py
python src/uplift_segmentado.py
python src/uplift_financeiro.py
python src/modelo_saida.py
python src/motor_decisao.py
python src/business_case.py
```

`python src/modelo_saida.py` grava o lote de scores de 30/09 em `dados/processados/`, fora do git (ver [docs/contrato_scores.md](docs/contrato_scores.md)). `python src/motor_decisao.py` lê esse lote e grava os cenários em `saidas/decisao/` e a decisão por assinante em `dados/processados/`, fora do git. `python src/business_case.py` lê os cenários do motor e gera `saidas/business_case/` e a planilha `docs/Vitaliza_ROI.xlsx`.

7. Extração com IA dos chamados e dos mapas. **Reproduzir os resultados versionados** (`saidas/extracao/`, `saidas/imagens/`) pede os arquivos locais de cada extração, fora do git: a rotulagem à mão (`rotulagem_*.csv`), a segunda rotulagem e as respostas já guardadas do Gemini (`extracao_*.csv`), em `dados/processados/extracao/` e `dados/processados/imagens/`. Com eles, `avaliar` roda de novo sem chamar a API. **Refazer a extração** pede também a chave do Gemini no `.env` local (`GEMINI_API_KEY`, nunca versionada) e uma nova rotulagem; os passos estão no início de cada script.

```bash
python src/extracao_imagens.py pixels
python src/extracao_tickets.py avaliar
python src/extracao_imagens.py avaliar
```

8. Personas (lê o motor, a campanha e, se existirem, os arquivos locais da extração) e testes:

```bash
python src/personas_evolucao.py
python -m unittest discover -s tests
```

9. App, em dois modos ([guia do app](docs/app_vitaliza.md)):

```powershell
# consulta ao lote real (pseudonimizado), com GenAI simulada: nenhum dado de cliente vai à API
$env:VITALIZA_SCORES_FILE = 'dados/processados/app_scores_corte_2026-09-30.json'
$env:VITALIZA_GENAI_SIMULADA = '1'
python src/app_vitaliza.py --decisao 'dados/processados/decisao_corte_2026-09-30.parquet' --chave 'dados/processados/app_chave_corte_2026-09-30.parquet' --variaveis 'dados/processados/app_variaveis_corte_2026-09-30.parquet'

# em outro terminal, sem VITALIZA_SCORES_FILE: chamada real ao Gemini com perfis fictícios
# (chave no .env; VITALIZA_GENAI_PROVEDOR=gemini, VITALIZA_HABILITAR_GENAI=1, VITALIZA_GENAI_SIMULADA=0)
python src/app_vitaliza.py --demo-modelo --port 8766
```

O app abre em http://127.0.0.1:8765 (ou 8766). Ele gera rascunhos de mensagem; nenhum contato é enviado.

Opcionalmente, execute `python src/inventario.py` para atualizar o inventário das bases.

## Conferência dos resultados

- Compare os indicadores do notebook 01 com os valores de referência do enunciado.
- Confira se a soma dos tamanhos dos segmentos corresponde à base de assinantes ativos.
- Compare `saidas/segmentacao/perfil_segmentos.csv` e `resumo_segmentos.json` com o relatório regenerado.
- Depois de rodar o motor e o business case, `git diff saidas/decisao saidas/business_case` deve sair vazio: os cenários são reproduzíveis. A planilha `docs/Vitaliza_ROI.xlsx` muda só nos metadados do arquivo.
- Registre divergências e verificações na revisão do pull request.

## Colaboração

Cada integrante deve trabalhar em uma branch, registrar alterações em commits identificáveis e abrir um pull request para revisão por outro integrante. A revisão deve indicar o que foi conferido e o que permanece pendente. A entrega deve incluir o link do repositório com acesso concedido ao professor, preservando o histórico de contribuições.

### Análise da campanha de agosto

- `src/segmentacao_historica.py`: segmentação pré-campanha.
- `src/uplift_segmentado.py`: análise ITT e inferência estatística.
- `src/uplift_financeiro.py`: LTV e sensibilidade financeira.
- `saidas/uplift/`: resultados consolidados.
- Metodologia: [Campanha de agosto](docs/metodologia.md#campanha-de-agosto--uplift-e-viabilidade-financeira).
