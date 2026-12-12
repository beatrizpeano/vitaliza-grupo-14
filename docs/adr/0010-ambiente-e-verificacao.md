# ADR 0010 · Ambiente com versões fixas e verificação manual, sem CI

- **Status:** Aceito, com lacuna registrada
- **Data:** 12/12/2026 (revisão do README e das dependências)
- **Responsáveis:** Beatriz (`requirements.txt`, desde 22/10); Vitor (revisão das dependências e `tests/test_receita.py`, PR #2); Milena (`tests/test_receita_conferencia.py`, PR #3); Beatriz (`tests/test_features.py`, PR #8); reprodução limpa de 01 a 03 por Luisa em 12/12/2026
- **Componente:** `.venv`, `requirements.txt`, `tests/`, `assert`s dos notebooks

## Contexto

O resultado precisa ser reproduzido por qualquer integrante e pelo professor. Versões diferentes de pandas ou scikit-learn podem mudar números
(o k-means depende da implementação). Os dados não estão no git ([ADR 0001](0001-dados-em-camadas.md)), então nenhum serviço externo consegue rodar os notebooks.

## Decisão

- **Python 3.10 numa `.venv`**, com versões fixas no `requirements.txt` (numpy 2.2.6, pandas 2.3.3, scikit-learn 1.7.2 etc.; o PR #5 acrescenta xgboost 3.2.0).
- **Testes unitários** em `tests/`: 4 para os cálculos de receita e 3 para as aberturas do app por corte (`tests/test_features.py`, PR #8).
  O PR #5 acrescenta 3 para o calendário de cobrança.
- **`assert`s nos notebooks** nos pontos em que um erro se propagaria: cobertura total da receita e soma dos segmentos (notebook 03); segmentos de 30/09 iguais aos do 03 (notebook 04, em revisão no PR #5).
- **Conferência na revisão do PR:** quem revisa registra o que conferiu e o que ficou pendente.
- **Sem CI:** não há `.github/workflows/`. O [pipeline](../arquitetura/pipeline.md) é executado à mão.

## Alternativas consideradas

- **CI rodando os notebooks:** impossível sem os dados no repositório.
- **CI rodando só os testes:** viável (os testes usam dados sintéticos), mas ainda não feito. É a lacuna deste ADR.
- **Versões livres no `requirements.txt`:** descartada; a reprodução deixaria de ser garantida.

## Consequências

- Reprodução conferida em 12/12/2026: notebooks 01 a 03 executados numa instalação limpa (Python 3.10.11). Os segmentos se repetem e o `resumo_segmentos.json` difere do versionado só por ruído de ponto flutuante (máximo 4×10⁻¹⁵).
- Versões fixas não bastam quando o algoritmo usa vários núcleos: na primeira versão do notebook 04, o XGBoost parou em 374 árvores numa máquina e em 295 em outra, e os três clientes do slide mudaram. A versão revisada do PR #5 usa `n_jobs=1` em todos os modelos e escolhe os clientes por regra; duas execuções do zero dão o mesmo `resumo_modelo.json`. O [pipeline](../arquitetura/pipeline.md) tem um ponto de conferência para isso.
- Um PR pode ser aberto com teste quebrado sem que ninguém perceba antes da revisão. Um workflow mínimo com `python -m unittest discover -s tests` fecharia essa lacuna.
- Os números de referência (14.059, 2.343, 14.753 e os tamanhos dos segmentos) estão nos `assert`s e nos [pontos de conferência do pipeline](../arquitetura/pipeline.md#1--fluxo-dos-dados).

## Fontes

`requirements.txt`; README ("Como reproduzir"); `tests/`; `docs/metodologia.md` ("Estado da revisão"); PR #5 (seção "O que foi validado").
