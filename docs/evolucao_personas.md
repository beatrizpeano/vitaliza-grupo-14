# Evolução das personas

Como as personas do grupo mudaram do Artefato 1 (07/11) até a versão final (16/12), e a tabela que o Slide 2 pede.
O roteiro manda partir das personas do Artefato 1, comparar com a devolutiva e ajustar. Para cada segmento, o slide
pede nome, tamanho, churn, critério de valor e o quadrante da matriz Valor × Risco.

Os números saem de `python src/personas_evolucao.py`, que grava
[`saidas/segmentacao/personas_evolucao.csv`](../saidas/segmentacao/personas_evolucao.csv) e
[`saidas/segmentacao/personas_slide2.csv`](../saidas/segmentacao/personas_slide2.csv). Base: 14.753 pagantes ativos em 30/09/2026.

## 1 · Linha do tempo

| Data | Versão | O que mudou | Por quê | Fonte |
|---|---|---|---|---|
| 07/11 | **1 · Artefato 1:** 4 personas (Ao ar livre, Em casa, Recém-chegados, Adormecidos) | k-means único com tempo de casa e índice social; uso dividido pela janela inteira de 90 dias | Primeira entrega | commit `0f47746`; Anexo A, decisões 1 e 2 |
| 12–13/11 | 1, com conferências | Teste do cotovelo, sensibilidade sem o índice social e sem quem não treinou, revisão da Milena | Justificar k = 4 | commits `d0f29be`, `6aaeea8`, `7df50ee` |
| 24/11 | Autoavaliação pela régua (Aula 5) | O repositório não registra a conclusão do grupo nessa autoavaliação | — | — |
| 01/12 | **Devolutiva do Artefato 1 (Aula 8)** | Apontou que as taxas de uso dividiam pela janela inteira de 90 dias: quem tinha acabado de assinar parecia usar pouco | Base da versão 2 | `decisoes.md` (10/12: "apontado na correção da entrega parcial"); Anexo A, decisão 1 |
| 10/12 | **2 · depois da devolutiva:** 5 personas, com os **Esporádicos** novos | Uso medido só no período pago; Recém-chegados por regra (menos de 3 meses); k-means com 4 grupos só com comportamento | A devolutiva mostrou que os novos pareciam usar pouco (0,78 treino por semana) e o desenho ficou instável (67,7% e 60,5% de estabilidade) | `decisoes.md` (10/12); [ADR 0005](adr/0005-segmentacao-regra-e-kmeans.md) |
| 12/12 | 2, com risco e efeito | Saída em 60 dias e AUC por persona; efeito da campanha de agosto por persona (exploratório) | Modelo de saída (#5) e campanha (#7) | `resumo_modelo.json`; `saidas/uplift/` |
| 13–16/12 | 2, com ação e mensagem | O que o motor faz com cada persona; hipóteses de intervenção (playbook); sinais de texto e imagem | Motor (#12, #15), business case (#14), chamados (#16) e mapas (#19) | `saidas/decisao/`; business case; `saidas/extracao/`; `saidas/imagens/` |
| 16/12 | 2, com o grupo **"não acordar"** | Anuais que já desligaram a renovação ficam sem contato | Na campanha, o contato aumentou a saída desses anuais (seção 4) | PR #21; `saidas/uplift/efeitos_segmentados.csv` |

## 2 · Antes e depois da devolutiva

| Persona | Artefato 1 (07/11) | Versão final (10/12) | Leitura |
|---|---|---|---|
| Ao ar livre | 5.624 (38,1%) · 2,41 treinos/semana | 4.358 (29,5%) · 2,64 | Mesma persona, mais enxuta: parte dos que treinavam pouco foi para os Esporádicos |
| Em casa | 4.390 (29,8%) · 2,26 | 3.808 (25,8%) · 2,33 | Idem |
| Recém-chegados | 2.298 (15,6%) · **0,78** | 3.037 (20,6%) · **2,49** | O 0,78 era um erro de medida (uso dividido pela janela inteira); no período pago, os novos treinam tanto quanto os regulares. Agora é uma regra (menos de 3 meses), não um grupo do k-means |
| Adormecidos | 2.441 (16,5%) · 0,16 · 50 dias sem treinar | 1.765 (12,0%) · 0,08 · 77 dias | Ficou só quem de fato parou |
| **Esporádicos** | não existia | 1.785 (12,1%) · 0,54 · 7 dias sem treinar | Persona nova: ainda treina, mas pouco. Estava misturada entre os Adormecidos e os regulares |

A saída de jul–set dos perfis iguais em 30/06 mostra o mesmo movimento: o Artefato 1 dava 21,5% aos Recém-chegados e 28,8% aos Adormecidos; na versão final, 18,8% e 27,9%, e os Esporádicos aparecem com 23,5%.

A comparação é por tamanho e critério. As duas versões não foram cruzadas pessoa a pessoa, porque isso exigiria rodar de novo o código de novembro.

## 3 · Tabela do Slide 2 (Valor × Risco)

Valor = receita líquida mensal por assinante (base: R$ 27,49). Risco = saída em 60 dias no teste de julho (base: 10,5%).

| Persona | Tamanho | Saída em 60 dias | Risco médio previsto em 30/09 | Receita por assinante | Tempo de casa | Quadrante |
|---|---:|---:|---:|---:|---:|---|
| **Recém-chegados** | 3.037 (20,6%) | 11,6% | 0,146 | R$ 29,97 | 1,3 mês | **alto valor · alto risco** |
| **Esporádicos** | 1.785 (12,1%) | 14,1% | 0,156 | R$ 24,69 | 11,1 meses | baixo valor · alto risco |
| **Adormecidos** | 1.765 (12,0%) | 20,7% | 0,194 | R$ 22,03 | 11,5 meses | baixo valor · alto risco |
| Ao ar livre | 4.358 (29,5%) | 6,4% | 0,088 | R$ 28,20 | 11,7 meses | alto valor · baixo risco |
| Em casa | 3.808 (25,8%) | 6,2% | 0,082 | R$ 28,52 | 11,4 meses | alto valor · baixo risco |

**Sugestão para o slide (3 ou 4 personas).** Recém-chegados, Esporádicos e Adormecidos, com os regulares (Ao ar livre e Em casa) numa linha só, como referência de baixo risco, e o grupo "não acordar" marcado à parte (seção 4). O título pode dizer a conclusão: *o risco está nos novos e em quem treina pouco, e só os novos combinam alto risco com alto valor.*

## 4 · O grupo "não acordar"

O roteiro pede que o Slide 2 marque o grupo "não acordar" (sleeping dogs) e diga por que ele fica fora da intervenção.

**Quem é:** os **2.082 anuais que já desligaram a renovação** em 30/09: 984 Adormecidos, 823 Esporádicos, 108 Ao ar livre, 96 Em casa e 71 Recém-chegados. Quase todos inativos (score médio de 0,25), e 532 renovam nos 60 dias seguintes.

**Por que fica fora:** na campanha de agosto, entre os anuais que renovavam na janela, o contato **aumentou** a saída:

| Grupo | Ação | Saída no controle | Saída com contato | Diferença (IC 95%) |
|---|---|---:|---:|---|
| Adormecidos anuais | conteúdo | 70,8% | 86,5% | +15,7 p.p. (+4,9 a +26,5) |
| Esporádicos anuais | cupom | 57,9% | 78,0% | +20,1 p.p. (+2,9 a +37,3) |

É o comportamento de "sleeping dog" descrito no enunciado: lembrar a assinatura a quem paga sem usar pode antecipar o cancelamento. Nos mensais, o padrão é parecido: quem já tinha desligado a renovação saiu 100%, com ou sem cupom (Anexo A, decisão 6). A leitura dos anuais é exploratória (grupos de 57 a 120, sem correção para múltiplos testes), e é por isso que o grupo fica sem contato em vez de virar alvo de um teste grande.

**O que o motor faz:** nada. Os 2.082 vão para o grupo `nao_acordar`, sem contato e sem custo (PR #21). O teste do anual fica só para quem ainda não desligou a renovação.

## 5 · Cartões atualizados

| | Recém-chegados | Esporádicos | Adormecidos | Ao ar livre | Em casa |
|---|---|---|---|---|---|
| **Comportamento** | 2,49 treinos/semana no período pago; 72% dos treinos nos últimos 30 dias | 0,54 treino/semana; 7 dias sem treinar | 0,08 treino/semana; 77 dias sem treinar | 2,64; 80% ao ar livre | 2,33; 15% ao ar livre |
| **Plano e renovação** | 38% anual; 4% com renovação desligada | 78% anual; **47%** com renovação desligada | **97%** anual; **56%** com renovação desligada | 53% anual; 3% | 50% anual; 4% |
| **O que o modelo prevê** | AUC 0,85 (o mais difícil de prever) | AUC 0,96 | AUC 0,99 | AUC 0,87 | AUC 0,87 |
| **Campanha de agosto, mensais** *(exploratório)* | cupom −5,7 p.p.; desafio −4,5 p.p. | cupom −3,3; desafio −1,4 | 30 mensais no controle: sem leitura | cupom −5,7; desafio −2,3 | cupom −5,2; desafio −4,9 |
| **O que o motor faz** | 1.809 elegíveis a ação; 1.316 recebem desafio, os demais ficam no controle | 385 elegíveis; 303 desafios | 43 elegíveis; 33 desafios | 2.032 elegíveis; 1.514 desafios | 1.838 elegíveis; 1.341 desafios |
| **Grupo "não acordar"** (sem contato) | 71 | **823** | **984** | 108 | 96 |
| **Hipótese de intervenção** (business case) | Formação de hábito; ativação em 7 dias | Metas flexíveis; regularidade | Retomada gradual, só quando elegível; cuidado com acordar quem paga sem usar | Desafios externos; frequência semanal | Variedade de treinos; recorrência |
| **Chamados nos 90 dias** (IA, #16) | 6,3% abriram chamado; motivo mais comum: **conta** | 2,7%; **cobrança** | 3,0%; **cancelamento** | 3,5%; conta | 3,5%; cobrança |
| **Mapa de calor** (#19) | 93% têm mapa; 2 trechos; calor 0,50 | 85%; 2 trechos; 0,51 | **40%**; 1 trecho; **0,35** | 100%; 2 trechos; 0,53 | 96%; 1 trecho; 0,44 |

**O que os cartões dizem para a recomendação**
- **Recém-chegados** são a prioridade: alto valor, risco acima da base, o grupo que o modelo menos antecipa (AUC 0,85) e o que mais abre chamado, quase sempre sobre a conta. Onboarding e acesso entram antes de oferta.
- **Esporádicos** são acionáveis, mas quase metade já desligou a renovação, e para esses a campanha não teve efeito (Anexo A, decisão 6). A ação vai para quem ainda não avisou.
- **Adormecidos** são quase todos anuais, e 984 deles já desligaram a renovação: são a maior parte do grupo "não acordar", junto com 823 Esporádicos. O mapa confirma o abandono: só 40% têm rota no período, e a rota é mais fraca.
- **Regulares** (Ao ar livre e Em casa) são a base de receita e de baixo risco: recebem o desafio padrão, e a modalidade orienta o conteúdo.

## 6 · Limites

- Os efeitos da campanha por persona são exploratórios: a segmentação de 09/08 usou 4 variáveis, sem as aberturas do app (antes da correção do #8), e nenhum efeito por persona ficou significativo com Bonferroni. O efeito que vale para a política é o dos mensais com a renovação ligada (Anexo A, decisão 6).
- Os sinais de chamados e mapas vêm de PRs ainda em revisão (#16 e #19). O script só os inclui quando os arquivos locais existem.
- O que o motor faz com cada persona sai de `saidas/decisao/`: depois do merge do #21, rodar `python src/personas_evolucao.py` de novo tira os anuais do teste antigo dos cartões.
- A conclusão da autoavaliação de 24/11 não está registrada no repositório.
- Valor é a receita líquida mensal por assinante, não o LTV individual; risco é a saída observada no teste de julho, não a prevista.
