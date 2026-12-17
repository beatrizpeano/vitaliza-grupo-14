# Registros de decisão de arquitetura (ADRs)

Um ADR registra uma decisão de **método ou de estrutura**: o contexto, o que foi decidido, as alternativas descartadas e as consequências.
Decisões de **limpeza de dados** (corrigir, remover ou marcar linhas) continuam no [decisoes.md](../../decisoes.md), como pede o [AGENTS.md](../../AGENTS.md).
A divisão entre os dois registros é proposta no [ADR 0009](0009-registro-de-decisoes-e-adrs.md).

Os ADRs de 0001 a 0006, o 0008 e o 0010 foram **escritos retroativamente em 12/12/2026**, a partir do `decisoes.md`, dos commits e da documentação.
A data de cada um é a da decisão original, e os responsáveis são os que aparecem nesses registros.
Onde o registro original não diz quem decidiu ou por quê, o ADR diz isso, em vez de supor. Alternativas que não aparecem em nenhum registro anterior estão marcadas com "(reconstruída em 12/12)".

Os componentes citados estão no [C4](../arquitetura/c4.md), e a ordem de execução está no [pipeline](../arquitetura/pipeline.md).

## Índice

| ADR | Decisão | Componente (C4) | Status |
|---|---|---|---|
| [0001](0001-dados-em-camadas.md) | Dados em camadas: brutos imutáveis, processados e saídas; dados fora do git | `dados/`, `saidas/` | Aceito |
| [0002](0002-notebooks-e-src.md) | Notebooks numerados orquestram; a lógica reutilizável fica em `src/` | Notebooks, `src/` | Aceito |
| [0003](0003-base-ativa-por-eventos.md) | Base ativa reconstruída por períodos pagos e eventos | Notebook 01 | Aceito |
| [0004](0004-features-por-data-de-corte.md) | Features por data de corte, janela de 90 dias, só período pago, sem vazamento | `features.py`, notebook 02 | Aceito |
| [0005](0005-segmentacao-regra-e-kmeans.md) | Segmentação em duas etapas: regra dos Recém-chegados e k-means com k = 4 | Notebook 03 | Aceito |
| [0006](0006-receita-oficial-e-conferencia.md) | Receita oficial pelo contrato vigente, com conferência independente | `receita.py`, `receita_conferencia.py`, scripts | Aceito |
| [0007](0007-modelo-de-saida.md) | Modelo de saída em 60 dias, com separação no tempo, e política de intervenção pela campanha | Notebook 04, `modelo_saida.py` | Aceito |
| [0008](0008-relatorios-gerados-por-script.md) | Relatórios gerados por script a partir dos resumos em JSON | `relatorio_*.py`, `graficos.py` | Aceito |
| [0009](0009-registro-de-decisoes-e-adrs.md) | `decisoes.md` para limpeza; ADRs para método e estrutura | `docs/`, `decisoes.md` | Proposto |
| [0010](0010-ambiente-e-verificacao.md) | Ambiente com versões fixas e verificação por `assert`s e testes, sem CI | `.venv`, `tests/` | Aceito, com lacuna |

## Modelo

Copie para `docs/adr/NNNN-titulo-curto.md`, com o próximo número livre. Um ADR aceito não é editado: se a decisão mudar,
escreva um novo ADR e marque o antigo como "Substituído por NNNN".

```markdown
# ADR NNNN · Título da decisão

- **Status:** Proposto | Aceito | Substituído por NNNN
- **Data:** dd/mm/aaaa
- **Responsáveis:** quem decidiu
- **Componente:** caixa do C4 afetada

## Contexto
O problema, com os números que o tornam visível.

## Decisão
O que foi decidido, de forma que outra pessoa consiga refazer.

## Alternativas consideradas
Cada alternativa e o motivo de ter sido descartada.

## Consequências
O que fica mais fácil, o que fica mais difícil e o que precisa ser vigiado.

## Fontes
Arquivos, células de notebook, linhas do decisoes.md e PRs.
```
