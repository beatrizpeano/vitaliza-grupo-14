# ADR 0001 · Dados em camadas, fora do git

- **Status:** Aceito
- **Data:** 22/10/2026 (estrutura inicial do projeto)
- **Responsáveis:** Beatriz (commit "Estrutura do projeto Vitaliza"); regra registrada no AGENTS.md
- **Componente:** `dados/brutos/`, `dados/processados/`, `saidas/`

## Contexto

O data room da Vitaliza chega como 12 arquivos (CSV e um parquet de atividades, com 1,25 milhão de treinos), mais a pasta de mapas de calor das rotas (`heatmaps_90d/`, separada por data, como pede o README), e várias pessoas analisam os mesmos dados.
Os arquivos têm problemas conhecidos (cobranças duplicadas, dois fusos, grafias variadas), e o `assinaturas.csv` é um retrato de 01/10/2026, não um histórico.
Sem uma regra, cada integrante poderia corrigir o original de um jeito e os números deixariam de bater entre as análises.

## Decisão

Três camadas, cada uma com um dono e uma regra:

| Camada | Conteúdo | Regra | No git? |
|---|---|---|---|
| `dados/brutos/` | Arquivos originais, sem renomear, e `heatmaps_90d/` | Nunca alterar, mover ou apagar; correções acontecem no código | Não |
| `dados/processados/` | Tabelas intermediárias (parquet) | Geradas pelos notebooks; podem ser apagadas e refeitas | Não |
| `saidas/` | CSV, JSON, gráficos e relatórios publicados | Geradas por notebooks e scripts; é o que o deck consome | Sim |

Toda correção de dado é feita no código e registrada no `decisoes.md`. O `src/inventario.py` compara os brutos com o dicionário sem alterá-los.

## Alternativas consideradas

- **Versionar os dados no git** (reconstruída em 12/12): descartada. São dados do case, de uso restrito ao curso, e os arquivos são grandes (o parquet de atividades tem 19 MB).
- **Corrigir os arquivos originais:** descartada. Perde a rastreabilidade: não se saberia mais o que veio do data room e o que foi decisão do grupo.
- **Banco de dados local** (reconstruída em 12/12): descartada. Exige instalação e manutenção para um volume que pandas lê em segundos.

## Consequências

- Qualquer integrante reproduz os resultados a partir dos mesmos originais, e as correções ficam visíveis no código e no `decisoes.md`.
- Cada pessoa precisa ter a própria cópia do data room em `dados/brutos/`, com os nomes originais. Se os arquivos estiverem em outra pasta (por exemplo, direto em `dados/`), os notebooks não os encontram. Os heatmaps ainda não são usados por nenhum notebook; só o `inventario.py` os lista.
- Como `dados/processados/` não vai para o git, um notebook só roda depois que os anteriores rodaram na mesma máquina ([pipeline](../arquitetura/pipeline.md)).
- As saídas versionadas podem ficar desatualizadas se alguém mudar o código e não reexecutar. A conferência é feita na revisão do PR ([ADR 0010](0010-ambiente-e-verificacao.md)).

## Fontes

AGENTS.md (seções "Os dados" e "Como trabalhar"); `.gitignore` (`dados/`); README ("Estrutura do projeto" e "Como reproduzir"); `src/inventario.py`.
