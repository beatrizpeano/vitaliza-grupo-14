"""Inventário de dados/brutos/ comparado com o dicionário de dados (PDF).

Só lê dados/brutos/; grava apenas saidas/inventario.md.
Uso (na pasta do projeto): .venv\\Scripts\\python.exe src\\inventario.py
"""
from datetime import date
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
BRUTOS = RAIZ / "dados" / "brutos"
SAIDA = RAIZ / "saidas" / "inventario.md"

# Dicionário transcrito de docs/Vitaliza - Dicionário de dados.pdf.
# O PDF não informa tipos: o tipo esperado abaixo foi deduzido da descrição.
#   id     = identificador          data = data ou data e hora
#   num    = número                 int  = número inteiro
#   cat    = lista fechada de valores dada pelo dicionário
#   texto  = texto livre ou categoria sem lista no dicionário
#   bool?  = provável sim/não, mas o dicionário não diz
#   n/i    = descrição não permite deduzir o tipo
#   mes    = texto no formato AAAA-MM
DICIONARIO = {
    "usuarios.csv": (64_948, {
        "user_id": ("id",), "email": ("texto",), "data_cadastro": ("data",),
        "data_nascimento": ("data",), "sexo": ("texto",), "cidade": ("texto",),
        "uf": ("texto",), "cep_prefixo": ("texto",), "canal_aquisicao": ("texto",),
        "sistema": ("texto",), "versao_app": ("texto",), "relogio_conectado": ("texto",),
    }),
    "assinaturas.csv": (32_643, {
        "assinatura_id": ("id",), "user_id": ("id",),
        "plano_atual": ("cat", ["mensal", "anual"]),
        "canal_cobranca": ("cat", ["app_store", "google_play", "web_cartao", "web_pix"]),
        "inicio": ("data",), "status_atual": ("n/i",), "renovacao_automatica": ("n/i",),
        "data_fim": ("data",), "motivo_fim": ("texto",),
    }),
    "amizades.csv": (113_480, {
        "seguidor_id": ("id",), "seguido_id": ("id",), "desde": ("data",),
    }),
    "campanha_ago26.csv": (14_120, {
        "user_id": ("id",),
        "grupo": ("cat", ["controle", "desafio", "cupom", "conteudo"]),
        "enviado_em": ("data",), "canal": ("cat", ["push+email"]),
        "titulo_mensagem": ("texto",),
        "oferta": ("cat", ["30pct_3_meses", "1_mes_gratis"]),
        "abriu_push": ("bool?",), "abriu_email": ("bool?",), "clicou": ("bool?",),
    }),
    "eventos_assinatura.csv": (275_565, {
        "user_id": ("id",), "data_hora": ("data",),
        "evento": ("cat", ["trial_iniciado", "trial_expirado", "assinatura_iniciada",
                           "renovacao", "renovacao_automatica_desligada",
                           "renovacao_automatica_religada", "periodo_carencia",
                           "assinatura_expirada", "cancelamento_web", "reembolso",
                           "chargeback"]),
        "plano": ("texto",), "canal_cobranca": ("texto",), "detalhe": ("texto",),
    }),
    "pagamentos.csv": (165_548, {
        "pagamento_id": ("id",), "user_id": ("id",), "data_hora": ("data",),
        "valor": ("num",),
        "metodo": ("cat", ["app_store", "google_play", "cartao", "pix_automatico"]),
        "status": ("cat", ["aprovado", "recusado", "estornado", "chargeback"]),
        "tentativa": ("int",),
    }),
    "uso_mensal.csv": (591_662, {
        "user_id": ("id",), "mes": ("mes",), "atividades": ("int",),
        "atividades_ar_livre": ("int",), "atividades_video": ("int",),
        "minutos": ("num",), "dias_ativos": ("int",), "sessoes_app": ("int",),
    }),
    "atividades.parquet": (1_254_475, {
        "atividade_id": ("id",), "user_id": ("id",), "inicio": ("data",),
        "tipo": ("texto",), "duracao_min": ("num",), "distancia_km": ("num",),
        "ritmo_min_km": ("num",), "fc_media": ("num",),
        "origem": ("cat", ["app", "garmin", "apple_health"]),
        "gps_ok": ("bool?",), "treino_com": ("id",),
    }),
    "onboarding.csv": (63_929, {
        "onboarding_id": ("id",), "user_id": ("id",), "respondido_em": ("data",),
        "objetivo_texto": ("texto",), "como_conheceu": ("texto",), "nivel": ("texto",),
        "dias_por_semana": ("texto",),
    }),
    "pesquisa_saida.csv": (643, {
        "resposta_id": ("id",), "user_id": ("id",), "respondido_em": ("data",),
        "motivo_principal": ("cat", ["preco", "nao_uso", "problema_tecnico",
                                     "outro_app", "saude", "outro"]),
        "comentario": ("texto",),
    }),
    "feed_posts.csv": (119_309, {
        "post_id": ("id",), "user_id": ("id",), "data_hora": ("data",),
        "texto": ("texto",), "curtidas": ("int",),
    }),
    "tickets_suporte.csv": (4_422, {
        "ticket_id": ("id",), "user_id": ("id",), "aberto_em": ("data",),
        "canal": ("cat", ["chat", "email", "loja"]), "texto_cliente": ("texto",),
        "categoria_atendente": ("texto",),
        "status": ("cat", ["resolvido", "aberto", "sem_resposta"]),
        "resolvido_em": ("data",),
    }),
}
HEATMAPS = {"2026-07-31": 12_426, "2026-09-30": 13_047}

NOME_TIPO = {"id": "identificador", "data": "data", "num": "número", "int": "inteiro",
             "cat": "categoria (lista)", "texto": "texto", "bool?": "sim/não (provável)",
             "n/i": "não informado", "mes": "AAAA-MM"}


def n(x):
    return f"{x:,}".replace(",", ".")


def pct(x, total):
    return f"{100 * x / total:.1f}%" if total else "-"


def ler(arquivo):
    caminho = BRUTOS / arquivo
    if caminho.suffix == ".parquet":
        return pd.read_parquet(caminho, engine="pyarrow")
    return pd.read_csv(caminho, low_memory=False)


def padroes(s, k=4):
    """Formatos mais comuns, trocando dígitos por 9 (ex.: 2026-01-05 -> 9999-99-99)."""
    vc = s.astype(str).str.replace(r"\d", "9", regex=True).value_counts()
    return ", ".join(f"`{p}` ({n(c)})" for p, c in vc.head(k).items()), len(vc)


def checar(s, esperado):
    """Compara a coluna com o tipo esperado. Devolve (observação, problema ou None)."""
    tipo = esperado[0]
    v = s.dropna()
    total = len(v)
    if total == 0:
        return "coluna toda vazia", "coluna toda vazia"

    if tipo == "data":
        if pd.api.types.is_datetime64_any_dtype(s):
            return "já lida como data", None
        txt = v.astype(str)
        conv = pd.to_datetime(txt, errors="coerce", format="ISO8601", utc=True)
        resto = txt[conv.isna()]
        if len(resto):
            conv2 = pd.to_datetime(resto, errors="coerce", format="mixed", utc=True)
            falhas = int(conv2.isna().sum())
        else:
            falhas = 0
        fmts, nfmts = padroes(txt)
        obs = f"texto; {nfmts} formato(s): {fmts}"
        if falhas:
            ex = ", ".join(f"`{x}`" for x in resto[conv2.isna()].unique()[:3])
            return obs, f"{n(falhas)} valor(es) não viram data (ex.: {ex})"
        if nfmts > 1:
            com_z = int(txt.str.endswith("Z").sum())
            nota = f"; {n(com_z)} terminam em \"Z\" (UTC)" if com_z else ""
            return obs, f"datas em {nfmts} formatos diferentes{nota}"
        return obs + "; todos viram data", None

    if tipo in ("num", "int"):
        if pd.api.types.is_bool_dtype(s):
            return "lida como booleano", "esperado número, veio booleano"
        num = pd.to_numeric(v, errors="coerce")
        falhas = int(num.isna().sum())
        obs = f"mín {num.min():g} · máx {num.max():g}" if num.notna().any() else ""
        if falhas:
            ex = ", ".join(f"`{x}`" for x in v[num.isna()].astype(str).unique()[:3])
            return obs, f"{n(falhas)} valor(es) não numéricos (ex.: {ex})"
        if tipo == "int" and ((num % 1) != 0).any():
            return obs, f"{n(int(((num % 1) != 0).sum()))} valor(es) com casas decimais"
        if not pd.api.types.is_numeric_dtype(s):
            return obs, f"lida como texto ({s.dtype}), mas todos os valores são números"
        return obs, None

    if tipo == "cat":
        permitidos = set(esperado[1])
        vc = v.astype(str).value_counts()
        fora = vc[~vc.index.isin(permitidos)]
        obs = ", ".join(f"`{k}` ({n(c)})" for k, c in vc.head(8).items())
        if len(vc) > 8:
            obs += f" … ({len(vc)} valores distintos)"
        if len(fora):
            ex = ", ".join(f"`{k}` ({n(c)})" for k, c in fora.head(6).items())
            mais = f" e mais {len(fora) - 6}" if len(fora) > 6 else ""
            return obs, f"{len(fora)} valor(es) fora da lista do dicionário: {ex}{mais}"
        return obs, None

    if tipo == "mes":
        ok = v.astype(str).str.fullmatch(r"\d{4}-\d{2}")
        fmts, _ = padroes(v)
        if (~ok).any():
            return fmts, f"{n(int((~ok).sum()))} valor(es) fora do formato AAAA-MM"
        return fmts, None

    if tipo == "bool?":
        vc = v.astype(str).value_counts()
        obs = ", ".join(f"`{k}` ({n(c)})" for k, c in vc.head(6).items())
        if len(vc) > 2:
            return obs, f"{len(vc)} valores distintos para um campo sim/não"
        return obs, None

    # id, texto, n/i: só descreve
    nu = v.nunique()
    if tipo == "texto" and pd.api.types.is_numeric_dtype(s):
        return (f"{n(nu)} valores distintos",
                f"esperado texto/código, lida como número ({s.dtype}): zeros à esquerda "
                f"se perdem ({n(int((v < 100).sum()))} valores abaixo de 100)")
    if tipo == "id":
        return f"{n(nu)} distintos ({pct(nu, total)} dos preenchidos)", None
    if nu <= 12:
        vc = v.astype(str).value_counts()
        return ", ".join(f"`{k}` ({n(c)})" for k, c in vc.items()), None
    return f"{n(nu)} valores distintos", None


def inventariar(arquivo, linhas_dic, colunas_dic):
    df = ler(arquivo)
    linhas, ncols = df.shape
    print(f"{arquivo}: {n(linhas)} linhas x {ncols} colunas (dicionário: {n(linhas_dic)})")
    problemas = []
    if linhas != linhas_dic:
        problemas.append(f"linhas: arquivo tem {n(linhas)}, dicionário diz {n(linhas_dic)}")
    faltam = [c for c in colunas_dic if c not in df.columns]
    sobram = [c for c in df.columns if c not in colunas_dic]
    if faltam:
        problemas.append("coluna(s) que faltam: " + ", ".join(f"`{c}`" for c in faltam))
    if sobram:
        problemas.append("coluna(s) a mais: " + ", ".join(f"`{c}`" for c in sobram))

    tabela = ["| Coluna | Tipo lido | Esperado (deduzido) | Vazios | Texto vazio ou só espaços | Observação |",
              "|---|---|---|---|---|---|"]
    for c in df.columns:
        s = df[c]
        vazios = int(s.isna().sum())
        espacos = 0
        if s.dtype == object:
            espacos = int(s.dropna().astype(str).str.strip().eq("").sum())
        esperado = colunas_dic.get(c)
        if esperado:
            obs, prob = checar(s, esperado)
            esp = NOME_TIPO[esperado[0]]
            if prob:
                problemas.append(f"`{c}`: {prob}")
        else:
            obs, esp = "não está no dicionário", "—"
        tabela.append(f"| `{c}` | {s.dtype} | {esp} | {n(vazios)} ({pct(vazios, linhas)}) "
                      f"| {n(espacos)} | {obs.replace('|', '/')} |")

    md = [f"## {arquivo}", "",
          f"- Linhas: **{n(linhas)}** (dicionário: {n(linhas_dic)})",
          f"- Colunas: **{ncols}** (dicionário: {len(colunas_dic)})", ""]
    md += tabela + [""]
    md += ["**O que não bate com o dicionário:**", ""]
    md += [f"- {p}" for p in problemas] if problemas else ["- nada encontrado"]
    md.append("")
    del df
    return md, problemas


def heatmaps():
    md = ["## heatmaps_90d/", "", "| Data | Imagens (.png) | Dicionário | Outros arquivos | Exemplo |",
          "|---|---|---|---|---|"]
    problemas = []
    pasta = BRUTOS / "heatmaps_90d"
    datas = sorted(p.name for p in pasta.iterdir() if p.is_dir())
    for d in datas:
        arqs = list((pasta / d).iterdir())
        pngs = sorted(a.name for a in arqs if a.suffix.lower() == ".png")
        outros = len(arqs) - len(pngs)
        esperado = HEATMAPS.get(d)
        md.append(f"| {d} | {n(len(pngs))} | {n(esperado) if esperado else '—'} | {outros} "
                  f"| `{pngs[0] if pngs else '-'}` |")
        print(f"heatmaps_90d/{d}: {n(len(pngs))} png (dicionário: {esperado})")
        if esperado is None:
            problemas.append(f"pasta `{d}` não está no dicionário")
        elif len(pngs) != esperado:
            problemas.append(f"`{d}`: {n(len(pngs))} imagens, dicionário diz {n(esperado)}")
    for d in HEATMAPS:
        if d not in datas:
            problemas.append(f"pasta `{d}` do dicionário não existe")
    md += ["", "O dicionário diz que cada arquivo se chama `<user_id>.png`.", "",
           "**O que não bate com o dicionário:**", ""]
    md += [f"- {p}" for p in problemas] if problemas else ["- nada encontrado"]
    md.append("")
    return md, problemas


def main():
    corpo, resumo = [], []
    for arquivo, (linhas, colunas) in DICIONARIO.items():
        md, probs = inventariar(arquivo, linhas, colunas)
        corpo += md
        resumo.append((arquivo, probs))
    md, probs = heatmaps()
    corpo += md
    resumo.append(("heatmaps_90d/", probs))

    extras = sorted(p.name for p in BRUTOS.iterdir()
                    if p.name not in DICIONARIO and p.name != "heatmaps_90d")

    topo = [
        "# Inventário de dados/brutos/", "",
        f"Gerado em {date.today():%d/%m/%Y} por `src/inventario.py`. Nenhum arquivo de "
        "dados/brutos/ foi alterado.", "",
        "Referência: `docs/Vitaliza - Dicionário de dados.pdf` (o `docs/dicionario_dados.md` "
        "não existe).", "",
        "## Como ler", "",
        "- **Tipo lido**: como o pandas leu a coluna. No parquet o tipo vem do arquivo; "
        "nos CSVs o pandas adivinha (`object` = texto ou mistura).",
        "- **Esperado (deduzido)**: o dicionário não informa tipos; este tipo foi deduzido da "
        "descrição de cada coluna. \"não informado\" = a descrição não permite deduzir.",
        "- **Vazios**: células vazias ou com marcadores que o pandas entende como ausentes "
        "(`NA`, `null`, `NaN`…). **Texto vazio ou só espaços**: texto vazio (`\"\"`) ou só com espaços, que o "
        "pandas não conta como vazio.",
        "- Para datas, a observação mostra os formatos encontrados, trocando cada dígito por 9.",
        "",
        "## Resumo: o que não bate com o dicionário", "",
    ]
    for arquivo, probs in resumo:
        if probs:
            topo.append(f"**{arquivo}**")
            topo += [f"- {p}" for p in probs]
            topo.append("")
        else:
            topo.append(f"**{arquivo}**: nada encontrado")
            topo.append("")
    if extras:
        topo += ["**Arquivos em dados/brutos/ fora do dicionário:** "
                 + ", ".join(f"`{e}`" for e in extras), ""]

    SAIDA.write_text("\n".join(topo + ["---", ""] + corpo), encoding="utf-8")
    print(f"\nSalvo em {SAIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
