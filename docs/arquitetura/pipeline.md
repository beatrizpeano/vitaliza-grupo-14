# Pipeline · fluxogramas

Dois fluxos: o dos **dados** (o que roda, em que ordem, e onde se confere) e o do **trabalho do grupo** (como uma mudança chega à `main`).
Não há CI: o pipeline é executado à mão, na ordem abaixo, com a `.venv` ativada ([ADR 0010](../adr/0010-ambiente-e-verificacao.md)).
Os componentes estão descritos no [C4](c4.md).

## 1 · Fluxo dos dados

Losangos = pontos de conferência. Se um deles falha, a execução para: nenhum número segue adiante sem ser explicado.

```mermaid
flowchart TD
    inicio(["Início: data room recebido"]) --> copia["Copiar os arquivos para dados/brutos/<br/>sem renomear nem alterar"]
    copia --> inv["src/inventario.py<br/>(opcional)"]
    inv --> o_inv[/"saidas/inventario.md"/]
    copia --> nb01["<b>Notebook 01 · Base</b><br/>deduplica pagamentos, converte fusos,<br/>exclui contas internas, reconstrói períodos"]
    nb01 --> c01{"Números do enunciado<br/>reproduzidos?"}
    c01 -- "não" --> corr01["Investigar e registrar<br/>em decisoes.md"] --> nb01
    c01 -- "sim" --> p01[("assinaturas_periodos.parquet<br/>serie_mensal.parquet")]

    p01 --> nb02["<b>Notebook 02 · EDA</b><br/>features.py em 30/06 e 30/09<br/>(janela de 90 dias, só período pago)"]
    nb02 --> c02{"Coorte 30/06: 14.059 ativos,<br/>2.343 saídas? Base 30/09: 14.753?"}
    c02 -- "não" --> corr02["Revisar features.py<br/>e o dicionário"] --> nb02
    c02 -- "sim" --> p02[("features_corte_2026-06-30.parquet<br/>features_corte_2026-09-30.parquet")]
    nb02 --> o02[/"saidas/eda/"/]

    p02 --> nb03["<b>Notebook 03 · Segmentação</b><br/>Recém-chegados por regra; k-means k = 4 nos demais;<br/>receita por cobrança efetiva (receita.py)"]
    nb03 --> c03{"Receita com cobertura total?<br/>Soma dos segmentos = base?"}
    c03 -- "não" --> corr03["Para: conferir situações<br/>de cobrança antes de publicar"] --> nb03
    c03 -- "sim" --> p03[("segmentos_corte_2026-09-30.parquet")]
    nb03 --> o03[/"saidas/segmentacao/<br/>resumo_segmentos.json"/]

    p01 --> nb04["<b>Notebook 04 · Modelo de saída</b><br/>XGBoost, coortes no tempo<br/>(modelo_saida.py grava o lote de 30/09)"]
    o03 -- "receita por assinante (LTV)" --> nb04
    p01 --> segh["src/segmentacao_historica.py<br/>segmentos em 09/08"]
    segh --> ups["src/uplift_segmentado.py<br/>efeito da campanha de agosto"]
    ups --> upf["src/uplift_financeiro.py<br/>LTV por plano e sensibilidade"]
    upf --> o_up[/"saidas/uplift/"/]
    o_up -. "reversão e LTV" .-> nb04
    nb04 --> c04{"Segmentos de 30/09 iguais aos do 03?<br/>Duas execuções dão o mesmo resumo?"}
    c04 -- "não" --> corr04["Reexecutar o 03, ou fixar<br/>sementes e núcleos"] --> nb04
    c04 -- "sim" --> o04[/"saidas/modelo/<br/>resumo_modelo.json"/]

    p01 --> rec["src/validar_receita.py<br/>src/comparar_receitas.py"]
    rec --> o_rec[/"saidas/financeiro/"/]
    tst["python -m unittest discover -s tests"] --> c_tst{"Testes de receita<br/>e de features passam?"}
    c_tst -- "não" --> corr_t["Corrigir receita*.py<br/>ou features.py"] --> tst
    c_tst -- "sim" --> rec

    o03 --> rel["src/relatorio_segmentacao.py<br/>src/relatorio_executivo.py"]
    o02 --> rel
    rel --> o_rel[/"relatorio_segmentacao_vitaliza.docx<br/>relatorio_executivo_vitaliza.pdf"/]

    o_rel --> deck(["Deck do grupo"])
    o04 --> deck
    o_rec --> deck
    o04 -- "lote de scores" --> motor["<b>src/motor_decisao.py</b><br/>controle, não acordar, orçamento"]
    o_up -- "efeito por ação e LTV" --> motor
    motor --> c_mot{"Cenários iguais aos<br/>versionados em saidas/decisao/?"}
    c_mot -- "não" --> corr_m["Explicar a diferença<br/>no PR e em decisoes.md"] --> motor
    c_mot -- "sim" --> o_dec[/"saidas/decisao/"/]
    o_dec --> bc["src/business_case.py"] --> o_bc[/"saidas/business_case/<br/>Vitaliza_ROI.xlsx"/]
    motor -- "decisão por cliente<br/>(dados/processados/)" --> app["<b>App web</b><br/>src/app_vitaliza.py<br/>gera rascunhos; não envia contatos"]
    o04 -- "modelo salvo:<br/>score recalculado a cada consulta" --> app
    app -. "mensagem de perfil fictício<br/>(lote real: GenAI simulada)" .-> gemini(["API do Gemini"])
    copia --> ext["src/extracao_tickets.py<br/>src/extracao_imagens.py"]
    ext -. "texto mascarado e imagens" .-> gemini
    ext --> c_ext{"Acerto conferido contra<br/>rotulagem à mão?"}
    c_ext -- "sim" --> o_ext[/"saidas/extracao/<br/>saidas/imagens/"/]
    o_dec --> pers["src/personas_evolucao.py"]
    o_ext --> pers
    pers --> o_pers[/"personas_slide2.csv"/]
    o_bc --> deck
    o_pers --> deck
    app -- "captura com ação e mensagem" --> deck

    classDef nb fill:#438dd5,stroke:#2e6295,color:#fff
    classDef chk fill:#fff3cd,stroke:#b58900,color:#000
    classDef dado fill:#e8eef5,stroke:#5d82a8,color:#000
    classDef ext fill:#999999,stroke:#6b6b6b,color:#fff
    class nb01,nb02,nb03,nb04,segh,ups,upf,motor,bc,app,ext,pers nb
    class c01,c02,c03,c04,c_tst,c_mot,c_ext chk
    class p01,p02,p03 dado
    class deck,gemini ext
```

### Ordem de execução

| Passo | Comando ou arquivo | Depende de | Produz |
|---|---|---|---|
| 0 | Copiar o data room para `dados/brutos/` | — | 12 arquivos originais e `heatmaps_90d/` |
| 1 | `notebooks/01_contar_e_medir_a_base.ipynb` | passo 0 | períodos e série mensal |
| 2 | `notebooks/02_eda.ipynb` | passo 1 | features em 30/06 e 30/09, `saidas/eda/` |
| 3 | `notebooks/03_segmentacao.ipynb` | passos 1 e 2 | segmentos, `saidas/segmentacao/` |
| 4 | `notebooks/04_modelo_saida.ipynb` | passos 1 a 3 | `saidas/modelo/` |
| 4b | `python src/segmentacao_historica.py`, depois `python src/uplift_segmentado.py` e `python src/uplift_financeiro.py` | passo 1 | segmentos de 09/08, `saidas/uplift/` |
| 5 | `python src/modelo_saida.py` | passos 1 a 4b | lote de scores de 30/09 em `dados/processados/` |
| 6 | `python src/motor_decisao.py` | passo 5 | `saidas/decisao/`, decisão por cliente em `dados/processados/` |
| 7 | `python src/business_case.py` | passo 6 | `saidas/business_case/`, `docs/Vitaliza_ROI.xlsx` |
| 8 | `python src/extracao_imagens.py pixels`, depois `python src/extracao_tickets.py avaliar` e `python src/extracao_imagens.py avaliar` | passos 0 a 3 e os arquivos locais da extração (rotulagem e respostas guardadas do Gemini); refazer a extração pede a chave no `.env` | `saidas/extracao/`, `saidas/imagens/` |
| 9 | `python src/personas_evolucao.py` | passos 4b, 6 e 8 | `saidas/segmentacao/personas_*.csv` |
| 10 | `python src/app_vitaliza.py`, com o lote ou `--demo-modelo` (ver o [guia do app](../app_vitaliza.md)) | passos 5 e 6 (lê o lote de scores e a decisão por cliente em `dados/processados/`) | app em http://127.0.0.1:8765; rascunhos de mensagem, sem envio |
| 11 | `python -m unittest discover -s tests` | — | conferência de receita, features, modelo, motor, app e extração |
| 12 | `python src/validar_receita.py` e `python src/comparar_receitas.py` | passo 1 | `saidas/financeiro/` |
| 13 | `python src/relatorio_segmentacao.py` e `python src/relatorio_executivo.py` | passos 2 e 3 | DOCX e PDF |

## 2 · Fluxo de trabalho do grupo

Como uma mudança chega à `main`, seguindo o [AGENTS.md](../../AGENTS.md) e a seção "Colaboração" do [README](../../README.md).
O ramo tracejado (ADR para decisões de método) é uma proposta do [ADR 0009](../adr/0009-registro-de-decisoes-e-adrs.md) e só vale se o grupo aceitar.

```mermaid
flowchart TD
    a(["Pergunta ou correção"]) --> b["Plano apresentado ao grupo<br/>(e aprovado, se feito com IA)"]
    b --> c["git switch main && git pull<br/>git switch -c nome-da-branch"]
    c --> d["Notebook ou script em notebooks/ ou src/<br/>mostrando linhas antes e depois de cada filtro"]
    d --> e{"Decisão de limpeza<br/>ou de método?"}
    e -- "limpeza" --> f["Nova linha em decisoes.md<br/>(motivo, critério, linhas afetadas, quem)"]
    e -. "método (proposto)" .-> g["ADR em docs/adr/<br/>(proposto no ADR 0009)"]
    e -- "nenhuma" --> h
    f --> h["Executar o notebook inteiro<br/>e os testes"]
    g --> h
    h --> i["Commits pequenos, em português,<br/>pela conta de quem fez"]
    i --> j["Push e pull request para a main"]
    j --> k["Revisão por outro integrante:<br/>o que foi conferido e o que ficou pendente"]
    k --> l{"Aprovado?"}
    l -- "pede mudanças" --> d
    l -- "sim" --> m(["Merge na main"])

    classDef prop fill:#ffffff,stroke:#2e6295,color:#000,stroke-dasharray: 5 5
    class g prop
```
