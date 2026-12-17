# Projeto Vitaliza · grupo 14

MBA em Inteligência Artificial e Dados para Negócios — Inteli.

**Objetivo desta etapa:** entender quem são os assinantes pagos da Vitaliza, como treinam, como utilizam o aplicativo e quais perfis de comportamento os diferenciam. A análise de saída e receita complementa a caracterização para orientar futuras decisões de retenção.

Data de corte: **30/09/2026**. A análise histórica de saída utiliza a coorte de 30/06/2026 e observa o trimestre seguinte.

## Por onde começar

| Ordem | Arquivo | Finalidade |
|---|---|---|
| 1 | [Contagem e medição da base](notebooks/01_contar_e_medir_a_base.ipynb) | Limpeza, definição de assinante ativo e conferência dos indicadores do case. |
| 2 | [Análise exploratória](notebooks/02_eda.ipynb) | Construção das variáveis por assinante, exploração de comportamento e comparação histórica com saída. |
| 3 | [Segmentação](notebooks/03_segmentacao.ipynb) | Separação dos Recém-chegados por tempo de assinatura, K-means dos demais, caracterização e testes de sensibilidade. |
| 4 | [Modelo de saída](notebooks/04_modelo_saida.ipynb) | Chance de sair em 60 dias, com separação no tempo (treino jan–mar, validação mai, teste jul): quatro modelos comparados, efeito da campanha de agosto por situação da renovação e por score, política de intervenção, score dos ativos em 30/09 e quatro clientes reais para o Slide 4. |
| 5 | [Relatório executivo](saidas/relatorio_executivo_vitaliza.pdf) | Retrato dos assinantes, diferenças entre perfis e prioridades de ação. |
| 6 | [Relatório técnico de segmentação](saidas/relatorio_segmentacao_vitaliza.docx) | Complemento da entrega parcial, atualizado com os segmentos e a receita por cobrança efetiva. |

Os notebooks 01 a 03 são a referência da entrega de Tecnologia. O notebook 02 contém a EDA da entrega. O notebook 04 depende das saídas dos três anteriores.

## Estrutura do projeto

| Pasta ou arquivo | Conteúdo |
|---|---|
| [docs/](docs/) | Enunciado e dicionário de dados originais do case. |
| [docs/arquitetura/](docs/arquitetura/) | Diagramas C4 (contexto, contêineres e componentes) e fluxogramas do pipeline. |
| [docs/adr/](docs/adr/README.md) | Registros de decisão de arquitetura (ADRs), um por componente. |
| `dados/brutos/` | Arquivos originais do data room, mantidos sem alterações. |
| `dados/processados/` | Tabelas intermediárias geradas pelos notebooks. |
| [notebooks/](notebooks/) | Etapas de análise, na ordem indicada acima. |
| [src/features.py](src/features.py) | Construção das variáveis por assinante. |
| [src/graficos.py](src/graficos.py) | Funções de visualização. |
| [src/modelo_saida.py](src/modelo_saida.py) | Coortes, pré-processamento, modelo salvo e lote de scores do modelo de saída ([contrato](docs/contrato_scores.md)). |
| [src/motor_decisao.py](src/motor_decisao.py) | Motor de decisão: quem contatar, com qual ação e canal, dentro do orçamento e dos tetos do CRM; cenários de ROI. |
| [src/extracao_tickets.py](src/extracao_tickets.py) | Extração com IA generativa (Gemini) dos chamados de suporte: amostra rotulada à mão, acerto, custo e modelo com e sem as variáveis extraídas. |
| [src/extracao_imagens.py](src/extracao_imagens.py) | Mapas de calor das rotas: medidas por contagem de pixels, leitura de uma amostra com IA (Gemini) e modelo com e sem as variáveis na coorte de 31/07. |
| [src/personas_evolucao.py](src/personas_evolucao.py) | Evolução das personas do Artefato 1 à versão final e tabela do Slide 2 (Valor × Risco); texto em [docs/evolucao_personas.md](docs/evolucao_personas.md). |
| [src/inventario.py](src/inventario.py) | Inventário das bases originais. |
| [src/relatorio_segmentacao.py](src/relatorio_segmentacao.py) | Geração do relatório técnico a partir das saídas dos notebooks. |
| [saidas/eda/](saidas/eda/) | Gráficos e tabelas da exploração. |
| [saidas/segmentacao/](saidas/segmentacao/) | Perfis, indicadores e gráficos dos segmentos. |
| [saidas/modelo/](saidas/modelo/) | Modelo de saída: métricas, efeitos da campanha, política e clientes (`resumo_modelo.json`), modelo e pré-processamento salvos, gráficos. |
| [saidas/decisao/](saidas/decisao/) | Cenários do motor de decisão (conservador, base e otimista) e resumos agregados, sem dados individuais. |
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
6. Na raiz do projeto, gere o relatório atualizado:

```bash
python src/relatorio_segmentacao.py
python src/relatorio_executivo.py
python src/modelo_saida.py
python src/motor_decisao.py
python -m unittest discover -s tests
```

`python src/modelo_saida.py` grava o lote de scores de 30/09 em `dados/processados/`, fora do git (ver [docs/contrato_scores.md](docs/contrato_scores.md)). `python src/motor_decisao.py` lê esse lote e grava os cenários em `saidas/decisao/` e a decisão por assinante em `dados/processados/`, fora do git.

Veja o [guia do app](docs/app_vitaliza.md) para simular uma ação, consultar o lote de decisões do motor e configurar a GenAI.

Opcionalmente, execute `python src/inventario.py` para atualizar o inventário das bases.

## Conferência dos resultados

- Compare os indicadores do notebook 01 com os valores de referência do enunciado.
- Confira se a soma dos tamanhos dos segmentos corresponde à base de assinantes ativos.
- Compare `saidas/segmentacao/perfil_segmentos.csv` e `resumo_segmentos.json` com o relatório regenerado.
- Registre divergências e verificações na revisão do pull request.

## Colaboração

Cada integrante deve trabalhar em uma branch, registrar alterações em commits identificáveis e abrir um pull request para revisão por outro integrante. A revisão deve indicar o que foi conferido e o que permanece pendente. A entrega deve incluir o link do repositório com acesso concedido ao professor, preservando o histórico de contribuições.

### Análise da campanha de agosto

- `src/segmentacao_historica.py`: segmentação pré-campanha.
- `src/uplift_segmentado.py`: análise ITT e inferência estatística.
- `src/uplift_financeiro.py`: LTV e sensibilidade financeira.
- `saidas/uplift/`: resultados consolidados.
- Metodologia: [Campanha de agosto](docs/metodologia.md#campanha-de-agosto--uplift-e-viabilidade-financeira).
