# Anexo B · Registro de uso de IA

Grupo 14 · Case Vitaliza

Cada entrada traz a ferramenta, para quê, um trecho do que a IA propôs e o que o grupo manteve, mudou ou descartou, com o motivo.
Cada integrante registra os próprios usos; Beatriz consolida.

## Como o grupo usou IA

Estas regras valeram para todo o trabalho e estão no [AGENTS.md](../../AGENTS.md):

- **Plano antes de tarefas com mais de um passo:** a IA apresenta o plano e só executa depois da aprovação de quem pediu.
- **Números à mostra:** linhas antes e depois de cada filtro e de cada junção. Toda decisão de limpeza vai para o `decisoes.md`, com motivo, critério e quantidade de linhas.
- **Nada sem revisão humana chega à `main`:** cada mudança passa por um PR revisado por outro integrante. Revisões e comentários redigidos com IA só eram publicados depois que a pessoa aprovava o texto.
- **Dados e chaves:** os dados brutos não são alterados, dados individuais (`user_id`) não vão para o git, e chaves de API ficam só no `.env`, que nunca é exibido.
- **Quando o dicionário não esclarece uma coluna,** a IA diz o que não encontrou, em vez de supor.

**Rastreabilidade:** 31 commits do repositório têm a linha `Co-Authored-By: Claude`. As linhas do `decisoes.md` feitas com IA dizem "Claude, plano aprovado por Beatriz".

---

## Beatriz · Claude Code (Anthropic), no terminal e no app desktop

Os usos de outubro e novembro estão registrados nos commits e no `decisoes.md`, mas a conversa com a IA não foi guardada. Nesses casos, o trecho é o que ficou registrado, e não o texto literal da IA.
Os usos de dezembro têm o texto literal, tirado das revisões e comentários publicados nos PRs ou da sessão de trabalho.

| # | Data | Para quê | O que a IA propôs (trecho) | O que o grupo fez | Por quê |
|---|---|---|---|---|---|
| B1 | 22–25/10/2026 | Inventário do data room e limpeza da base (notebook 01) | Registrado no `decisoes.md`: "Cobranças gravadas duas vezes [...] Remover (manter a 1ª cópia)"; horários de lojas em UTC convertidos para Brasília; contas internas excluídas. *Sem texto literal guardado.* | **Manteve**, depois de conferir as contagens | As contagens batiam com os números do enunciado (ponto de conferência do notebook 01) |
| B2 | 07–12/11/2026 | EDA e segmentação da entrega parcial | k-means único com tempo de casa e índice social, com teste do cotovelo para escolher k (commits `0f47746` e `d0f29be`). *Sem texto literal guardado.* | **Descartou em 10/12** | A devolutiva mostrou que as taxas penalizavam os novos, e o desenho ficou instável (67,7% e 60,5% de estabilidade). Ver Anexo A, decisões 1 e 2 |
| B3 | 10/12/2026 | Corrigir as medidas de uso e refazer a segmentação | Duas opções de desenho para o grupo escolher: k-means com k = 4 em todos ("B") ou Recém-chegados por regra e k-means nos demais ("híbrido"), com silhueta, ARI e sensibilidade de cada uma (registrado no `decisoes.md`). | **Manteve a opção híbrida**, escolhida pelo grupo | Silhueta 0,35 contra 0,23 e estabilidade de 94% a 97%. A escolha final entre as duas foi do grupo, não da IA |
| B4 | 12/12/2026 | Comparar os dois cálculos de receita (revisão do PR #3) | Código de `src/comparar_receitas.py`: "Compara, conta a conta, os dois cálculos de receita mensal equivalente em 30/09/2026." | **Manteve** e entregou à Milena, que incorporou ao PR #3 | A comparação mostrou valores idênticos nas 14.719 contas comuns e explicou a diferença em 34 contas |
| B5 | 12/12/2026 | Revisar a análise da campanha de agosto (PR #7) | "Dividindo o uplift pela saída do controle: cupom no mensal reverte 39% das saídas, desafio no mensal 24%, e no anual a reversão é zero." | **Mudou:** o 39% do mensal foi mantido; o "zero" do anual foi **descartado** | O Vitor mostrou que só 1.225 dos 8.341 anuais podiam sair na janela; o resultado é inconclusivo. Beatriz publicou a correção no PR #7 (Anexo A, decisão 7) |
| B6 | 12/12/2026 | Diagnosticar por que a segmentação de 09/08 mudava (revisão do PR #7) | "O `uso_mensal.csv` é mensal, e `montar_features("2026-08-09")` soma o mês de agosto inteiro, incluindo aberturas depois de 09/08." A correção proposta foi usar só meses completos até o corte (PR #8). | **Manteve**, com testes sintéticos acrescentados antes do merge | A correção não muda nada nos cortes de fim de mês e elimina o vazamento em 09/08 (Anexo A, decisão 4) |
| B7 | 12/12/2026 | Revisar o modelo de saída (PR #5) | "Quem já tinha desligado a renovação saiu todo, com ou sem cupom. [...] usar reversão por situação da renovação: 0 para quem desligou e cerca de 52% (cupom) para quem está com ela ligada." | **Manteve**: virou a regra de elegibilidade do modelo e do motor | A separação foi refeita pela Luisa no notebook 04 e conferida pelo grupo (Anexo A, decisão 6) |
| B8 | 12/12/2026 | Revisar a versão final do PR #5 | "O texto diz que 'o enunciado não dá o custo de push e e-mail', mas a seção 03 dá: push com 'custo desprezível' e e-mail a R$ 0,01 por envio." | **Manteve**: a Luisa corrigiu no PR #11 | Conferido no enunciado. A reserva dos contatos caiu de R$ 2.443 para R$ 61 |
| B9 | 13/12/2026 | Escrever o motor de decisão (PR #12) | Primeira versão: "Uma só fonte de regras para o lote inteiro (alocar) e para um cliente (decidir_cliente, usado pelo app)." | **Mudou** depois da revisão: o app passou a usar `recomendar`, que segue a decisão gravada no lote | O Vitor e a Luisa mostraram que `decidir_cliente` ignorava o controle e o orçamento: o app contataria 885 pessoas do controle (Anexo A, decisão 8) |
| B10 | 13/12/2026 | Revisar o app (PR #9) | "Hoje o pedido à API leva só o segmento e o texto de referência. [...] vale montar o prompt com o que o motor e o lote já dão, sem dados pessoais." | Publicado como comentário; **em andamento** no PR #9 | Proposta de mudança no prompt da GenAI; a decisão é do Vitor e do grupo |

**Erros da IA que o grupo pegou**

- **B5:** a afirmação "no anual a reversão é zero" estava errada, e o Vitor a corrigiu na revisão.
- **Revisão de uma versão antiga:** uma revisão do PR #7 redigida com a IA foi publicada 28 segundos depois de um commit novo da Milena e comentava a versão anterior. Beatriz conferiu a versão nova antes de aprovar.
- **Texto do motor:** na primeira versão do ajuste do motor, a IA descreveu os braços do piloto como "do mesmo tamanho", mas eles são de 300, 1.500 e 1.800. O texto foi corrigido antes do commit.

---

## Vitor · *a preencher até 17/12*

Ferramentas usadas: *(por exemplo, Claude Code: há 17 commits seus no repositório, alguns com `Co-Authored-By: Claude`)*

| # | Data | Para quê | O que a IA propôs (trecho) | O que o grupo fez | Por quê |
|---|---|---|---|---|---|
| V1 | | | | Manteve / mudou / descartou | |

Sugestões do que registrar: a revisão complementar (PR #2), a receita pelo contrato vigente (`src/receita.py`), o app e a integração com a GenAI (PR #9), o prompt usado e uma chamada real com o custo por mensagem.

## Luisa · *a preencher até 17/12*

Ferramentas usadas: *(os commits do modelo de saída e dos ADRs têm `Co-Authored-By: Claude`)*

| # | Data | Para quê | O que a IA propôs (trecho) | O que o grupo fez | Por quê |
|---|---|---|---|---|---|
| L1 | | | | Manteve / mudou / descartou | |

Sugestões do que registrar: o notebook 04 (primeira versão em 92 dias e a reescrita), a calibração de Platt, os ADRs e os diagramas C4 (PR #6).

## Milena · *a preencher até 17/12*

Ferramentas usadas:

| # | Data | Para quê | O que a IA propôs (trecho) | O que o grupo fez | Por quê |
|---|---|---|---|---|---|
| M1 | | | | Manteve / mudou / descartou | |

Sugestões do que registrar: a conferência da receita (PR #3), a análise da campanha de agosto (PR #7), o motor do PR #10 e o deck.
