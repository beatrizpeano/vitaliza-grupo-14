# ADR 0009 · `decisoes.md` para limpeza; ADRs para método e estrutura

- **Status:** Proposto (depende de acordo do grupo)
- **Data:** 12/12/2026
- **Responsáveis:** Luisa
- **Componente:** `decisoes.md`, `docs/adr/`

## Contexto

O `decisoes.md` registra bem as decisões de limpeza, linha a linha, como pede o AGENTS.md (motivo, critério, linhas afetadas, quem).
Com o tempo, ele passou a receber também decisões de método: desenho da segmentação, receita oficial, threshold do modelo.
Nessas, a tabela não tem lugar para alternativas descartadas nem para consequências, e uma decisão substituída só aparece no texto da linha (por exemplo, "substitui a decisão de 07/11").

## Decisão

- **`decisoes.md` continua como está** para limpeza e marcação de dados (corrigir, remover ou marcar), com a quantidade de linhas afetadas.
- **Decisões de método e estrutura ganham um ADR** em `docs/adr/`: quando muda o desenho de uma etapa, a fonte de um número oficial ou um componente do [C4](../arquitetura/c4.md).
- Quando uma decisão aparece nos dois registros, a linha do `decisoes.md` aponta para o ADR.
- ADR aceito não é editado; uma mudança gera um novo ADR que substitui o antigo.

## Alternativas consideradas

- **Só o `decisoes.md`:** é o que existe hoje; funciona para limpeza, mas perde as alternativas e as consequências das decisões de método.
- **Só ADRs:** descartada. O AGENTS.md exige o `decisoes.md`, e um ADR por linha de limpeza seria excessivo.

## Consequências

- As decisões de método passam a ter alternativas e consequências escritas, que é o que a revisão e a banca costumam perguntar.
- Mais um lugar para manter. A regra de quando escrever um ADR precisa estar clara para não virar burocracia.
- Se o grupo aceitar, o AGENTS.md e a seção "Colaboração" do README devem mencionar os ADRs. Isso fica para um PR separado, com o acordo de todos.

## Fontes

AGENTS.md ("Como trabalhar"); `decisoes.md`; [fluxo de trabalho do grupo](../arquitetura/pipeline.md#2--fluxo-de-trabalho-do-grupo).
