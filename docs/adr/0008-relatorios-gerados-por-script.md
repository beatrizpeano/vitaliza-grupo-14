# ADR 0008 · Relatórios gerados por script a partir dos resumos em JSON

- **Status:** Aceito
- **Data:** 07/11/2026 (relatório de segmentação); 12/12/2026 (executivo separado)
- **Responsáveis:** Beatriz (relatório técnico); Vitor (executivo, PR #2)
- **Componente:** `src/relatorio_segmentacao.py`, `src/relatorio_executivo.py`, `src/graficos.py` · DOCX e PDF em `saidas/`

## Contexto

Os relatórios para Negócios repetem dezenas de números dos notebooks, e os notebooks foram reexecutados várias vezes depois das revisões
(commits de 12/11 a 15/11/2026 e de 10/12 a 12/12/2026). Copiados à mão, esses números passariam a divergir do notebook a cada reexecução.
O registro não diz se houve divergência de fato antes dessa decisão.

## Decisão

- Os notebooks gravam os números num resumo estruturado: `saidas/segmentacao/resumo_segmentos.json` (notebook 03) e `saidas/eda/saida_por_variavel.csv` (notebook 02).
- `relatorio_segmentacao.py` gera o DOCX técnico e `relatorio_executivo.py` gera o PDF executivo **só a partir desses arquivos**, sem recalcular nada.
- `graficos.py` define um estilo único para todos os gráficos, com paleta validada para daltonismo.

## Alternativas consideradas

- **Editar o DOCX à mão** (reconstruída em 12/12): descartado; os números ficam desatualizados a cada mudança.
- **Exportar o notebook como relatório** (reconstruída em 12/12): descartado; mistura código e texto de negócio.
- **Recalcular nos scripts** (reconstruída em 12/12): descartado; criaria uma segunda fonte para o mesmo número.

## Consequências

- Mudou o notebook, basta reexecutá-lo e rodar o script: relatório e notebook dizem a mesma coisa.
- O JSON vira um contrato: renomear uma chave quebra o relatório. Por isso o notebook 03 grava os nomes de forma explícita.
- O notebook 04 (em revisão no PR #5) segue o mesmo padrão com `saidas/modelo/resumo_modelo.json`, mas ainda não há script que o transforme em relatório.

## Fontes

Cabeçalhos de `src/relatorio_segmentacao.py` e `src/relatorio_executivo.py`; `src/graficos.py`; README ("Como reproduzir", passo 6).
