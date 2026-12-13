# ADR 0002 · Notebooks numerados orquestram; a lógica fica em `src/`

- **Status:** Aceito
- **Data:** 07/11/2026 (criação de `src/features.py` e `src/graficos.py` na semana 5)
- **Responsáveis:** Beatriz; o registro não diz se a escolha foi discutida em grupo
- **Componente:** Notebooks 01 a 04, `src/`

## Contexto

A análise precisa ser lida por quem não programa (o relatório e o deck saem dela), e o AGENTS.md exige mostrar as linhas antes e depois de cada filtro e junção.
Ao mesmo tempo, a mesma lógica é usada mais de uma vez: as features são montadas em dois cortes (30/06 e 30/09), e a receita é usada pelo notebook 03 e por dois scripts de conferência.

## Decisão

- **Notebooks numerados (01 a 04)** fazem a orquestração: leem, chamam funções, conferem e explicam cada etapa em texto, na ordem em que devem rodar.
- **`src/`** guarda a lógica usada em mais de um lugar ou que precisa de teste: `features.py` (variáveis por corte), `receita.py` e `receita_conferencia.py` (receita), `graficos.py` (estilo), além dos scripts de relatório, de conferência e da campanha de agosto (`segmentacao_historica.py`, `uplift_*.py`).
- Os notebooks importam de `src/` com `sys.path.insert(0, RAIZ / "src")`.

## Alternativas consideradas

- **Tudo nos notebooks:** descartada. A montagem das features teria de ser copiada para cada corte, e a receita não poderia ser testada.
- **Só scripts, sem notebooks:** descartada. Perde a explicação passo a passo que o curso e a revisão pedem.
- **Ferramenta de pipeline (Make, DVC, Kedro):** não foi considerada no registro. Para quatro notebooks em sequência, a ordem no README tem sido suficiente.

## Consequências

- `features.py` e `receita.py` são as fontes únicas desses cálculos; mudar um deles muda todos os notebooks que o usam.
- A ordem de execução é manual ([pipeline](../arquitetura/pipeline.md)).
- Algumas funções ainda são copiadas entre notebooks: o notebook 04 (PR #5) copia `matriz` e `nomear` do notebook 03. Um `assert` confere que a cópia reproduz os segmentos, mas uma mudança no 03 exige atualizar o 04. Mover essas funções para `src/` resolveria isso.

## Fontes

README ("Estrutura do projeto"); `src/features.py`; célula 2 dos notebooks 02 e 03; PR #5.
