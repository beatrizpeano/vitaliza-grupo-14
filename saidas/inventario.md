# Inventário de dados/brutos/

Gerado em 22/10/2026 por `src/inventario.py`. Nenhum arquivo de dados/brutos/ foi alterado.

Referência: `docs/Vitaliza - Dicionário de dados.pdf` (o `docs/dicionario_dados.md` não existe).

## Como ler

- **Tipo lido**: como o pandas leu a coluna. No parquet o tipo vem do arquivo; nos CSVs o pandas adivinha (`object` = texto ou mistura).
- **Esperado (deduzido)**: o dicionário não informa tipos; este tipo foi deduzido da descrição de cada coluna. "não informado" = a descrição não permite deduzir.
- **Vazios**: células vazias ou com marcadores que o pandas entende como ausentes (`NA`, `null`, `NaN`…). **Texto vazio ou só espaços**: texto vazio (`""`) ou só com espaços, que o pandas não conta como vazio.
- Para datas, a observação mostra os formatos encontrados, trocando cada dígito por 9.

## Resumo: o que não bate com o dicionário

**usuarios.csv**
- `cep_prefixo`: esperado texto/código, lida como número (float64): zeros à esquerda se perdem (26.677 valores abaixo de 100)

**assinaturas.csv**
- `plano_atual`: 1 valor(es) fora da lista do dicionário: `cortesia` (60)
- `canal_cobranca`: 1 valor(es) fora da lista do dicionário: `interno` (60)

**amizades.csv**: nada encontrado

**campanha_ago26.csv**: nada encontrado

**eventos_assinatura.csv**
- `data_hora`: datas em 2 formatos diferentes; 186.323 terminam em "Z" (UTC)

**pagamentos.csv**
- `data_hora`: datas em 2 formatos diferentes; 112.126 terminam em "Z" (UTC)
- `valor`: 19.750 valor(es) não numéricos (ex.: `R$ 34,90`, `R$ 299,90`, `R$ 239,90`)

**uso_mensal.csv**: nada encontrado

**atividades.parquet**: nada encontrado

**onboarding.csv**: nada encontrado

**pesquisa_saida.csv**: nada encontrado

**feed_posts.csv**: nada encontrado

**tickets_suporte.csv**: nada encontrado

**heatmaps_90d/**: nada encontrado

---

## usuarios.csv

- Linhas: **64.948** (dicionário: 64.948)
- Colunas: **12** (dicionário: 12)

| Coluna | Tipo lido | Esperado (deduzido) | Vazios | Texto vazio ou só espaços | Observação |
|---|---|---|---|---|---|
| `user_id` | object | identificador | 0 (0.0%) | 0 | 64.948 distintos (100.0% dos preenchidos) |
| `email` | object | texto | 0 (0.0%) | 0 | 64.948 valores distintos |
| `data_cadastro` | object | data | 0 (0.0%) | 0 | texto; 1 formato(s): `9999-99-99 99:99:99` (64.948); todos viram data |
| `data_nascimento` | object | data | 3.301 (5.1%) | 0 | texto; 1 formato(s): `9999-99-99` (61.647); todos viram data |
| `sexo` | object | texto | 3.142 (4.8%) | 0 | `F` (19.330), `M` (17.646), `Fem` (6.657), `feminino` (6.520), `Masc` (5.838), `masculino` (5.815) |
| `cidade` | object | texto | 0 (0.0%) | 0 | 36 valores distintos |
| `uf` | object | texto | 0 (0.0%) | 0 | `SP` (31.994), `RJ` (7.513), `MG` (4.550), `PR` (3.922), `DF` (3.268), `RS` (3.267), `SC` (2.674), `GO` (1.950), `PE` (1.940), `CE` (1.939), `BA` (1.931) |
| `cep_prefixo` | float64 | texto | 1.894 (2.9%) | 0 | 208 valores distintos |
| `canal_aquisicao` | object | texto | 0 (0.0%) | 0 | `organico` (18.531), `influenciador` (14.067), `meta_ads` (11.939), `indicacao` (8.117), `google_ads` (6.801), `parceria_corporativa` (5.433), `interno` (60) |
| `sistema` | object | texto | 0 (0.0%) | 0 | `android` (28.027), `ios` (20.854), `iOS` (7.463), `Android` (7.124), `IOS` (1.480) |
| `versao_app` | object | texto | 0 (0.0%) | 0 | `5.4.1` (20.010), `5.4.0` (19.996), `5.3.2` (9.899), `5.3.0` (9.795), `5.1.0` (2.644), `4.9.8` (2.604) |
| `relogio_conectado` | object | texto | 0 (0.0%) | 0 | `nenhum` (40.159), `garmin` (13.403), `apple_watch` (11.386) |

**O que não bate com o dicionário:**

- `cep_prefixo`: esperado texto/código, lida como número (float64): zeros à esquerda se perdem (26.677 valores abaixo de 100)

## assinaturas.csv

- Linhas: **32.643** (dicionário: 32.643)
- Colunas: **9** (dicionário: 9)

| Coluna | Tipo lido | Esperado (deduzido) | Vazios | Texto vazio ou só espaços | Observação |
|---|---|---|---|---|---|
| `assinatura_id` | object | identificador | 0 (0.0%) | 0 | 32.643 distintos (100.0% dos preenchidos) |
| `user_id` | object | identificador | 0 (0.0%) | 0 | 32.643 distintos (100.0% dos preenchidos) |
| `plano_atual` | object | categoria (lista) | 0 (0.0%) | 0 | `mensal` (19.556), `anual` (13.027), `cortesia` (60) |
| `canal_cobranca` | object | categoria (lista) | 0 (0.0%) | 0 | `app_store` (11.170), `google_play` (10.948), `web_cartao` (7.087), `web_pix` (3.378), `interno` (60) |
| `inicio` | object | data | 0 (0.0%) | 0 | texto; 1 formato(s): `9999-99-99` (32.643); todos viram data |
| `status_atual` | object | não informado | 0 (0.0%) | 0 | `expirada` (17.758), `ativa` (14.813), `reembolsada` (72) |
| `renovacao_automatica` | object | não informado | 0 (0.0%) | 0 | `nao` (20.140), `sim` (12.503) |
| `data_fim` | object | data | 14.813 (45.4%) | 0 | texto; 1 formato(s): `9999-99-99` (17.830); todos viram data |
| `motivo_fim` | object | texto | 14.813 (45.4%) | 0 | `renovacao_desligada` (16.145), `falha_pagamento` (1.321), `chargeback` (292), `reembolso` (72) |

**O que não bate com o dicionário:**

- `plano_atual`: 1 valor(es) fora da lista do dicionário: `cortesia` (60)
- `canal_cobranca`: 1 valor(es) fora da lista do dicionário: `interno` (60)

## amizades.csv

- Linhas: **113.480** (dicionário: 113.480)
- Colunas: **3** (dicionário: 3)

| Coluna | Tipo lido | Esperado (deduzido) | Vazios | Texto vazio ou só espaços | Observação |
|---|---|---|---|---|---|
| `seguidor_id` | object | identificador | 0 (0.0%) | 0 | 50.455 distintos (44.5% dos preenchidos) |
| `seguido_id` | object | identificador | 0 (0.0%) | 0 | 50.547 distintos (44.5% dos preenchidos) |
| `desde` | object | data | 0 (0.0%) | 0 | texto; 1 formato(s): `9999-99-99` (113.480); todos viram data |

**O que não bate com o dicionário:**

- nada encontrado

## campanha_ago26.csv

- Linhas: **14.120** (dicionário: 14.120)
- Colunas: **9** (dicionário: 9)

| Coluna | Tipo lido | Esperado (deduzido) | Vazios | Texto vazio ou só espaços | Observação |
|---|---|---|---|---|---|
| `user_id` | object | identificador | 0 (0.0%) | 0 | 14.120 distintos (100.0% dos preenchidos) |
| `grupo` | object | categoria (lista) | 0 (0.0%) | 0 | `controle` (3.579), `conteudo` (3.554), `desafio` (3.515), `cupom` (3.472) |
| `enviado_em` | object | data | 3.579 (25.3%) | 0 | texto; 1 formato(s): `9999-99-99 99:99:99` (10.541); todos viram data |
| `canal` | object | categoria (lista) | 3.579 (25.3%) | 0 | `push+email` (10.541) |
| `titulo_mensagem` | object | texto | 3.579 (25.3%) | 0 | `Seu plano de treino personalizado está pronto` (3.554), `Novo desafio de 6 semanas montado para você` (3.515), `Oferta para voltar a treinar` (3.472) |
| `oferta` | object | categoria (lista) | 10.648 (75.4%) | 0 | `1_mes_gratis` (2.052), `30pct_3_meses` (1.420) |
| `abriu_push` | bool | sim/não (provável) | 0 (0.0%) | 0 | `False` (10.808), `True` (3.312) |
| `abriu_email` | bool | sim/não (provável) | 0 (0.0%) | 0 | `False` (12.176), `True` (1.944) |
| `clicou` | bool | sim/não (provável) | 0 (0.0%) | 0 | `False` (12.516), `True` (1.604) |

**O que não bate com o dicionário:**

- nada encontrado

## eventos_assinatura.csv

- Linhas: **275.565** (dicionário: 275.565)
- Colunas: **6** (dicionário: 6)

| Coluna | Tipo lido | Esperado (deduzido) | Vazios | Texto vazio ou só espaços | Observação |
|---|---|---|---|---|---|
| `user_id` | object | identificador | 0 (0.0%) | 0 | 52.196 distintos (18.9% dos preenchidos) |
| `data_hora` | object | data | 0 (0.0%) | 0 | texto; 2 formato(s): `9999-99-99T99:99:99Z` (186.323), `9999-99-99 99:99:99` (89.242) |
| `evento` | object | categoria (lista) | 0 (0.0%) | 0 | `renovacao` (132.606), `trial_iniciado` (46.996), `assinatura_iniciada` (27.383), `renovacao_automatica_desligada` (26.923), `trial_expirado` (19.143), `assinatura_expirada` (17.830), `renovacao_automatica_religada` (1.798), `periodo_carencia` (1.346) … (11 valores distintos) |
| `plano` | object | texto | 72.873 (26.4%) | 0 | `mensal` (170.993), `anual` (31.699) |
| `canal_cobranca` | object | texto | 0 (0.0%) | 0 | `google_play` (93.582), `app_store` (92.741), `web_cartao` (58.775), `web_pix` (30.467) |
| `detalhe` | object | texto | 269.494 (97.8%) | 0 | `renovacao_desligada` (5.139), `falha_pagamento` (800), `chargeback` (109), `reembolso` (23) |

**O que não bate com o dicionário:**

- `data_hora`: datas em 2 formatos diferentes; 186.323 terminam em "Z" (UTC)

## pagamentos.csv

- Linhas: **165.548** (dicionário: 165.548)
- Colunas: **7** (dicionário: 7)

| Coluna | Tipo lido | Esperado (deduzido) | Vazios | Texto vazio ou só espaços | Observação |
|---|---|---|---|---|---|
| `pagamento_id` | object | identificador | 0 (0.0%) | 0 | 165.548 distintos (100.0% dos preenchidos) |
| `user_id` | object | identificador | 0 (0.0%) | 0 | 31.782 distintos (19.2% dos preenchidos) |
| `data_hora` | object | data | 0 (0.0%) | 0 | texto; 2 formato(s): `9999-99-99T99:99:99Z` (112.126), `9999-99-99 99:99:99` (53.422) |
| `valor` | object | número | 0 (0.0%) | 0 | mín -299.9 · máx 299.9 |
| `metodo` | object | categoria (lista) | 0 (0.0%) | 0 | `app_store` (57.020), `google_play` (55.106), `cartao` (34.676), `pix_automatico` (18.746) |
| `status` | object | categoria (lista) | 0 (0.0%) | 0 | `aprovado` (161.930), `recusado` (3.250), `chargeback` (296), `estornado` (72) |
| `tentativa` | int64 | inteiro | 0 (0.0%) | 0 | mín 1 · máx 2 |

**O que não bate com o dicionário:**

- `data_hora`: datas em 2 formatos diferentes; 112.126 terminam em "Z" (UTC)
- `valor`: 19.750 valor(es) não numéricos (ex.: `R$ 34,90`, `R$ 299,90`, `R$ 239,90`)

## uso_mensal.csv

- Linhas: **591.662** (dicionário: 591.662)
- Colunas: **8** (dicionário: 8)

| Coluna | Tipo lido | Esperado (deduzido) | Vazios | Texto vazio ou só espaços | Observação |
|---|---|---|---|---|---|
| `user_id` | object | identificador | 0 (0.0%) | 0 | 63.830 distintos (10.8% dos preenchidos) |
| `mes` | object | AAAA-MM | 0 (0.0%) | 0 | `9999-99` (591.662) |
| `atividades` | int64 | inteiro | 0 (0.0%) | 0 | mín 0 · máx 68 |
| `atividades_ar_livre` | int64 | inteiro | 0 (0.0%) | 0 | mín 0 · máx 53 |
| `atividades_video` | int64 | inteiro | 0 (0.0%) | 0 | mín 0 · máx 57 |
| `minutos` | int64 | número | 0 (0.0%) | 0 | mín 0 · máx 8228 |
| `dias_ativos` | int64 | inteiro | 0 (0.0%) | 0 | mín 0 · máx 30 |
| `sessoes_app` | int64 | inteiro | 0 (0.0%) | 0 | mín 0 · máx 153 |

**O que não bate com o dicionário:**

- nada encontrado

## atividades.parquet

- Linhas: **1.254.475** (dicionário: 1.254.475)
- Colunas: **11** (dicionário: 11)

| Coluna | Tipo lido | Esperado (deduzido) | Vazios | Texto vazio ou só espaços | Observação |
|---|---|---|---|---|---|
| `atividade_id` | object | identificador | 0 (0.0%) | 0 | 1.254.475 distintos (100.0% dos preenchidos) |
| `user_id` | object | identificador | 0 (0.0%) | 0 | 36.551 distintos (2.9% dos preenchidos) |
| `inicio` | object | data | 0 (0.0%) | 0 | texto; 1 formato(s): `9999-99-99 99:99:99` (1.254.475); todos viram data |
| `tipo` | object | texto | 0 (0.0%) | 0 | `corrida` (223.818), `run` (162.108), `funcional` (145.476), `caminhada` (118.024), `yoga` (113.849), `forca` (112.704), `hiit` (109.934), `walk` (88.509), `strength` (85.548), `pedal` (53.740), `ride` (40.765) |
| `duracao_min` | float64 | número | 0 (0.0%) | 0 | mín 0 · máx 543.9 |
| `distancia_km` | float64 | número | 574.835 (45.8%) | 0 | mín 0 · máx 10012.8 |
| `ritmo_min_km` | float64 | número | 582.290 (46.4%) | 0 | mín 1.8 · máx 13 |
| `fc_media` | float64 | número | 764.987 (61.0%) | 0 | mín 61 · máx 195 |
| `origem` | object | categoria (lista) | 0 (0.0%) | 0 | `app` (881.706), `garmin` (207.954), `apple_health` (164.815) |
| `gps_ok` | bool | sim/não (provável) | 0 (0.0%) | 0 | `True` (1.239.696), `False` (14.779) |
| `treino_com` | object | identificador | 0 (0.0%) | 1.240.338 | 2.766 distintos (0.2% dos preenchidos) |

**O que não bate com o dicionário:**

- nada encontrado

## onboarding.csv

- Linhas: **63.929** (dicionário: 63.929)
- Colunas: **7** (dicionário: 7)

| Coluna | Tipo lido | Esperado (deduzido) | Vazios | Texto vazio ou só espaços | Observação |
|---|---|---|---|---|---|
| `onboarding_id` | object | identificador | 0 (0.0%) | 0 | 63.929 distintos (100.0% dos preenchidos) |
| `user_id` | object | identificador | 0 (0.0%) | 0 | 63.929 distintos (100.0% dos preenchidos) |
| `respondido_em` | object | data | 0 (0.0%) | 0 | texto; 1 formato(s): `9999-99-99` (63.929); todos viram data |
| `objetivo_texto` | object | texto | 5.467 (8.6%) | 0 | 17.189 valores distintos |
| `como_conheceu` | object | texto | 4.586 (7.2%) | 0 | 571 valores distintos |
| `nivel` | object | texto | 4.513 (7.1%) | 0 | `intermediario` (25.631), `iniciante` (23.682), `avancado` (10.103) |
| `dias_por_semana` | object | texto | 6.368 (10.0%) | 0 | 22 valores distintos |

**O que não bate com o dicionário:**

- nada encontrado

## pesquisa_saida.csv

- Linhas: **643** (dicionário: 643)
- Colunas: **5** (dicionário: 5)

| Coluna | Tipo lido | Esperado (deduzido) | Vazios | Texto vazio ou só espaços | Observação |
|---|---|---|---|---|---|
| `resposta_id` | object | identificador | 0 (0.0%) | 0 | 643 distintos (100.0% dos preenchidos) |
| `user_id` | object | identificador | 0 (0.0%) | 0 | 641 distintos (99.7% dos preenchidos) |
| `respondido_em` | object | data | 0 (0.0%) | 0 | texto; 1 formato(s): `9999-99-99` (643); todos viram data |
| `motivo_principal` | object | categoria (lista) | 0 (0.0%) | 0 | `preco` (264), `outro` (223), `nao_uso` (81), `outro_app` (34), `problema_tecnico` (27), `saude` (14) |
| `comentario` | object | texto | 183 (28.5%) | 0 | 142 valores distintos |

**O que não bate com o dicionário:**

- nada encontrado

## feed_posts.csv

- Linhas: **119.309** (dicionário: 119.309)
- Colunas: **5** (dicionário: 5)

| Coluna | Tipo lido | Esperado (deduzido) | Vazios | Texto vazio ou só espaços | Observação |
|---|---|---|---|---|---|
| `post_id` | object | identificador | 0 (0.0%) | 0 | 119.309 distintos (100.0% dos preenchidos) |
| `user_id` | object | identificador | 0 (0.0%) | 0 | 26.899 distintos (22.5% dos preenchidos) |
| `data_hora` | object | data | 0 (0.0%) | 0 | texto; 1 formato(s): `9999-99-99 99:99:99` (119.309); todos viram data |
| `texto` | object | texto | 0 (0.0%) | 0 | 31.620 valores distintos |
| `curtidas` | int64 | inteiro | 0 (0.0%) | 0 | mín 0 · máx 38 |

**O que não bate com o dicionário:**

- nada encontrado

## tickets_suporte.csv

- Linhas: **4.422** (dicionário: 4.422)
- Colunas: **8** (dicionário: 8)

| Coluna | Tipo lido | Esperado (deduzido) | Vazios | Texto vazio ou só espaços | Observação |
|---|---|---|---|---|---|
| `ticket_id` | object | identificador | 0 (0.0%) | 0 | 4.422 distintos (100.0% dos preenchidos) |
| `user_id` | object | identificador | 0 (0.0%) | 0 | 3.989 distintos (90.2% dos preenchidos) |
| `aberto_em` | object | data | 0 (0.0%) | 0 | texto; 1 formato(s): `9999-99-99 99:99:99` (4.422); todos viram data |
| `canal` | object | categoria (lista) | 0 (0.0%) | 0 | `chat` (2.195), `email` (1.120), `loja` (1.107) |
| `texto_cliente` | object | texto | 0 (0.0%) | 0 | 303 valores distintos |
| `categoria_atendente` | object | texto | 0 (0.0%) | 0 | `tecnico` (961), `cancelamento` (913), `conta` (757), `cobranca` (651), `conteudo` (588), `duvida_geral` (552) |
| `status` | object | categoria (lista) | 0 (0.0%) | 0 | `resolvido` (2.917), `aberto` (981), `sem_resposta` (524) |
| `resolvido_em` | object | data | 1.505 (34.0%) | 0 | texto; 1 formato(s): `9999-99-99` (2.917); todos viram data |

**O que não bate com o dicionário:**

- nada encontrado

## heatmaps_90d/

| Data | Imagens (.png) | Dicionário | Outros arquivos | Exemplo |
|---|---|---|---|---|
| 2026-07-31 | 12.426 | 12.426 | 0 | `u_0001651d.png` |
| 2026-09-30 | 13.047 | 13.047 | 0 | `u_0001651d.png` |

O dicionário diz que cada arquivo se chama `<user_id>.png`.

**O que não bate com o dicionário:**

- nada encontrado
