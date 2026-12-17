"""Mapas de calor das rotas (heatmaps_90d) como variáveis: contagem de pixels e leitura com IA (objetivo 5).

O enunciado pede ler a imagem "contando pixels por cor" ou "com um modelo que interpreta imagem" e comparar os dois
caminhos. Aqui:

- pixels: todas as imagens das duas datas viram cinco medidas da rota (cobertura, calor médio e alto, trechos, espalhamento);
- IA: uma amostra de 100 mapas de 31/07 é lida pelo Gemini em três campos com valores fechados (ESQUEMA);
  30 deles são rotulados à mão para conferir o acerto, e os 100 servem para medir a concordância com os pixels;
- valor para a previsão: na coorte de 31/07 (a única data com imagem e saída conhecida), validação cruzada do XGBoost
  com e sem as variáveis de pixel. O modelo oficial treina em jan–mar, quando não há imagem.

Uso, na raiz do projeto (com a .venv ativada):

    python src/extracao_imagens.py pixels     # medidas de todas as imagens -> dados/processados/imagens/
    python src/extracao_imagens.py amostra    # 100 mapas para a IA e 30 para rotular à mão
    python src/extracao_imagens.py extrair    # Gemini (GEMINI_API_KEY no .env); a imagem vai sem o nome do arquivo
    python src/extracao_imagens.py avaliar    # acerto, concordância com os pixels e custo
    python src/extracao_imagens.py comparar   # coorte de 31/07 com e sem as variáveis de pixel
    python src/extracao_imagens.py concordancia  # segunda rotulagem cega (rotulagem_mapas_segunda.csv) contra a primeira

Lê dados/brutos/heatmaps_90d/ sem alterar. Medidas por assinante ficam em dados/processados/imagens/ (fora do git);
em saidas/imagens/ ficam só agregados.
"""
import base64
import io
import json
import shutil
import sys
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motor_decisao import CAMBIO_BRL_USD, TARIFA_IA_USD_1M as TARIFA_USD_1M  # noqa: E402  (tarifa do Gemini, PR #18)

RAIZ = Path(__file__).resolve().parent.parent
MAPAS = RAIZ / "dados" / "brutos" / "heatmaps_90d"
PROC = RAIZ / "dados" / "processados" / "imagens"
SAIDA = RAIZ / "saidas" / "imagens"
DATAS = ["2026-07-31", "2026-09-30"]
MODELO_GEMINI = "gemini-3.1-flash-lite"            # o mesmo do app (PR #9) e da extração dos chamados (PR #16)
URL_GEMINI = f"https://generativelanguage.googleapis.com/v1beta/models/{MODELO_GEMINI}:generateContent"
POR_CHAMADA = 10                     # imagens por chamada à API
CUSTO_COBRADO_RS = 0.0               # chave do nível gratuito (confirmado por Beatriz em 16/12/2026)

# Rota: pixels quentes (amarelo -> laranja -> vermelho). O fundo (bege, ruas brancas, avenidas amarelo-claro,
# parques verdes, água azul) tem vermelho menos azul de no máximo 60; a rota, acima de 70 (conferido em 400 mapas).
LIMIAR_QUENTE = 70
TRECHO_MINIMO = 5                    # pixels; manchas menores são ruído de borda

ESQUEMA = {
    "variedade_rotas": {
        "uma": "um único trajeto ou circuito",
        "poucas": "dois ou três trajetos diferentes",
        "muitas": "quatro ou mais trajetos diferentes, espalhados pelo mapa",
    },
    "repeticao": {
        "baixa": "rota quase toda amarela: cada trecho percorrido poucas vezes",
        "media": "mistura de amarelo e laranja",
        "alta": "rota laranja ou vermelha: os mesmos trechos repetidos muitas vezes",
    },
    "ambiente": {
        "parque": "a rota fica quase toda dentro ou em volta de áreas verdes",
        "ruas": "a rota fica quase toda nas ruas e avenidas",
        "misto": "parte em áreas verdes, parte nas ruas",
    },
}
CAMPOS = list(ESQUEMA)
INSTRUCAO = (
    "Cada imagem é o mapa de calor das rotas de treino ao ar livre de um assinante de um app de corrida, em 90 dias. "
    "O fundo é um mapa estilizado: bege, ruas brancas, avenidas amarelo-claro, parques verdes e água azul. "
    "A rota é a linha amarela, laranja ou vermelha: quanto mais forte a cor, mais vezes o trecho foi percorrido. "
    "Para cada imagem, devolva exatamente um valor por campo, da lista. Não invente valores.\n\n"
    + "\n".join(f"{campo}:\n" + "\n".join(f"- {v}: {d}" for v, d in valores.items())
                for campo, valores in ESQUEMA.items())
)


def _config(nome, arquivo=RAIZ / ".env"):
    """Valor de uma variável do ambiente ou do .env. O valor nunca é impresso."""
    import os
    if os.environ.get(nome):
        return os.environ[nome]
    if arquivo.is_file():
        for linha in arquivo.read_text(encoding="utf-8-sig").splitlines():
            chave, sep, valor = linha.partition("=")
            if sep and chave.strip() == nome:
                return valor.strip().strip("'\"")
    return None


def _com_espera(funcao, tentativas=5, espera=30.0):
    """Repete a chamada quando a API responde 429 (limite por minuto) ou 5xx (instabilidade)."""
    import time
    import urllib.error
    for k in range(tentativas):
        try:
            return funcao()
        except urllib.error.HTTPError as erro:
            if erro.code not in (429, 500, 502, 503, 504) or k == tentativas - 1:
                raise
            print(f"API respondeu {erro.code}: nova tentativa em {espera * (k + 1):.0f} s")
            time.sleep(espera * (k + 1))


# ---------------------------------------------------------------- contagem de pixels

def mascara_rota(rgb):
    """True nos pixels de rota de uma imagem RGB (altura × largura × 3)."""
    rgb = rgb.astype(int)
    return (rgb[..., 0] - rgb[..., 2]) > LIMIAR_QUENTE


def medidas(rgb):
    """Cinco medidas da rota: cobertura, calor médio e no percentil 90, trechos e espalhamento."""
    rota = mascara_rota(rgb)
    n = int(rota.sum())
    if n == 0:
        return {"rota_pct": 0.0, "calor_medio": 0.0, "calor_p90": 0.0, "trechos": 0, "espalhamento": 0.0}
    calor = np.clip((235 - rgb[..., 1].astype(float)[rota]) / 135, 0, 1)   # amarelo (G≈235) = 0; vermelho = 1
    rotulos, k = ndimage.label(rota, structure=np.ones((3, 3)))
    tamanhos = np.bincount(rotulos.ravel())[1:]
    lin, col = np.nonzero(rota)
    diag = np.hypot(*rgb.shape[:2])
    return {"rota_pct": n / rota.size, "calor_medio": float(calor.mean()), "calor_p90": float(np.quantile(calor, 0.9)),
            "trechos": int((tamanhos >= TRECHO_MINIMO).sum()),
            "espalhamento": float(np.hypot(lin.max() - lin.min(), col.max() - col.min()) / diag)}


def ler_rgb(arquivo):
    return np.asarray(Image.open(arquivo).convert("RGB"))


def medir_pasta(data):
    pasta = MAPAS / data
    linhas = [{"user_id": f.stem, **medidas(ler_rgb(f))} for f in sorted(pasta.glob("*.png"))]
    return pd.DataFrame(linhas).assign(data=data)


# ---------------------------------------------------------------- amostra, rotulagem e Gemini

def sortear_amostra(px, n=100, n_mao=30, semente=42):
    """n mapas de 31/07, estratificados por trechos e calor (tercis); os n_mao primeiros vão para a rotulagem à mão."""
    d = px[px["data"].eq(DATAS[0]) & px["rota_pct"].gt(0)].copy()
    d["estrato"] = (pd.qcut(d["trechos"].rank(method="first"), 3, labels=False).astype(str) + "-"
                    + pd.qcut(d["calor_medio"].rank(method="first"), 3, labels=False).astype(str))
    rng = np.random.default_rng(semente)
    por = n // d["estrato"].nunique() + 1
    partes = [g.iloc[rng.permutation(len(g))[:por]] for _, g in d.groupby("estrato")]
    amostra = pd.concat(partes).sample(frac=1, random_state=semente).head(n).reset_index(drop=True)
    amostra["codigo"] = [f"IMG-{k + 1:03d}" for k in range(len(amostra))]
    amostra["rotular_a_mao"] = amostra.index < n_mao
    return amostra[["codigo", "user_id", "rotular_a_mao"]]


def _png_base64(arquivo, lado=384):
    """A imagem ampliada para o modelo enxergar os trechos finos; nada do nome do arquivo vai junto."""
    im = Image.open(arquivo).convert("RGB").resize((lado, lado), Image.NEAREST)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _esquema_resposta():
    item = {"type": "OBJECT", "properties": {"id": {"type": "STRING"},
                                             **{c: {"type": "STRING", "enum": list(v)} for c, v in ESQUEMA.items()}},
            "required": ["id", *CAMPOS]}
    return {"type": "ARRAY", "items": item}


def validar_resposta(itens, ids):
    """Confere que cada id voltou uma vez, com valores do esquema. O modelo às vezes devolve "imagem 3" em vez de "3"."""
    df = pd.DataFrame(itens)
    if "id" in df:
        df["id"] = df["id"].astype(str).str.extract(r"(\d+)", expand=False)
    if sorted(df.get("id", pd.Series(dtype=str))) != sorted(ids):
        raise ValueError("a resposta não traz exatamente os ids enviados")
    for campo, valores in ESQUEMA.items():
        if not df[campo].isin(list(valores)).all():
            raise ValueError(f"valor fora do esquema em {campo}")
    return df[["id", *CAMPOS]]


def classificar(arquivos, chave, abrir=urllib.request.urlopen):
    """Uma chamada com até POR_CHAMADA imagens. Vai a posição no lote e a imagem; o nome do arquivo (user_id) não."""
    posicoes = [str(k + 1) for k in range(len(arquivos))]
    partes = [{"text": INSTRUCAO}]
    for p, a in zip(posicoes, arquivos):
        partes += [{"text": f"imagem {p}"}, {"inline_data": {"mime_type": "image/png", "data": _png_base64(a)}}]
    payload = {"contents": [{"role": "user", "parts": partes}],
               "generationConfig": {"responseMimeType": "application/json", "responseSchema": _esquema_resposta(),
                                    "temperature": 0}}
    req = urllib.request.Request(URL_GEMINI, data=json.dumps(payload).encode("utf-8"), method="POST",
                                 headers={"x-goog-api-key": chave, "Content-Type": "application/json"})
    with abrir(req, timeout=120) as resposta:
        data = json.load(resposta)
    texto = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"] if not p.get("thought"))
    uso = data.get("usageMetadata", {})
    tokens = {"entrada": uso.get("promptTokenCount", 0),
              "saida": uso.get("candidatesTokenCount", 0) + uso.get("thoughtsTokenCount", 0)}
    return validar_resposta(json.loads(texto), posicoes), tokens


def extrair(amostra, chave, cache=PROC / "extracao_imagens.csv", abrir=urllib.request.urlopen, espera=30.0):
    feito = pd.read_csv(cache) if cache.is_file() else pd.DataFrame()
    falta = amostra[~amostra["codigo"].isin(feito.get("codigo", pd.Series(dtype=str)))]
    print(f"mapas na amostra: {len(amostra)} | já extraídos: {len(amostra) - len(falta)} | a extrair: {len(falta)}")
    proxima = int(feito["chamada"].max()) + 1 if len(feito) else 1
    for k in range(0, len(falta), POR_CHAMADA):
        lote = falta.iloc[k: k + POR_CHAMADA]
        arquivos = [MAPAS / DATAS[0] / f"{u}.png" for u in lote["user_id"]]
        campos, tokens = _com_espera(lambda: classificar(arquivos, chave, abrir), espera=espera)
        campos["codigo"] = campos["id"].map(dict(zip([str(i + 1) for i in range(len(lote))], lote["codigo"])))
        campos = campos.drop(columns="id").assign(chamada=proxima, tokens_entrada=tokens["entrada"] / len(lote),
                                                  tokens_saida=tokens["saida"] / len(lote))
        feito = campos if feito.empty else pd.concat([feito, campos], ignore_index=True)
        cache.parent.mkdir(parents=True, exist_ok=True)
        feito.to_csv(cache, index=False)
        proxima += 1
    return feito


# ---------------------------------------------------------------- avaliação

def categorias_pixel(px, referencia=None):
    """As medidas de pixel traduzidas para o esquema da IA, para medir a concordância dos dois caminhos.

    Variedade pelos trechos (1, 2–3, 4 ou mais). Repetição pelos tercis do calor médio na referência (todos os mapas
    de 31/07): o calor médio vai de 0 a cerca de 0,73, então cortes fixos deixariam quase tudo em "média".
    """
    referencia = px if referencia is None else referencia
    cortes = [-np.inf, *referencia["calor_medio"].quantile([1 / 3, 2 / 3]).to_list(), np.inf]
    variedade = pd.cut(px["trechos"], [-1, 1, 3, np.inf], labels=["uma", "poucas", "muitas"]).astype(str)
    repeticao = pd.cut(px["calor_medio"], cortes, labels=["baixa", "media", "alta"]).astype(str)
    return pd.DataFrame({"variedade_rotas": variedade, "repeticao": repeticao}, index=px.index)


def acerto(rotulos, extracao):
    r = rotulos.dropna(subset=CAMPOS)
    r = r[r[CAMPOS].astype(str).apply(lambda s: s.str.strip().ne("")).all(axis=1)]
    m = r.merge(extracao[["codigo", *CAMPOS]], on="codigo", suffixes=("_mao", "_ia"))
    return pd.DataFrame([{"campo": c, "mapas": len(m),
                          "acerto": float((m[f"{c}_mao"].astype(str).str.strip() == m[f"{c}_ia"]).mean()) if len(m) else np.nan}
                         for c in CAMPOS])


def ic_wilson(acertos, n, z=1.959964):
    """Intervalo de 95% de Wilson para uma proporção (adequado a amostras pequenas como a de 30 mapas)."""
    if n == 0:
        return np.nan, np.nan
    p = acertos / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - m) / d, (c + m) / d


def mcnemar_exato(b, c):
    """McNemar exato (binomial bilateral) nos pares discordantes: b = só uma fonte acerta, c = só a outra acerta.

    Compara IA e pixels nos mesmos mapas, o que os intervalos de Wilson, um para cada fonte, não fazem.
    """
    from scipy.stats import binomtest
    return float(binomtest(b, b + c, 0.5).pvalue) if b + c else 1.0


def concordancia_rotuladores(primeira, segunda):
    """Concordância bruta e kappa de Cohen por campo, nos mapas rotulados pelas duas pessoas."""
    from sklearn.metrics import cohen_kappa_score
    # caixa, espaços e acentos não contam ("Média" = "media")
    limpa = lambda r: r.assign(**{c: r[c].astype(str).str.strip().str.lower().str.normalize("NFKD")
                                    .str.encode("ascii", "ignore").str.decode("ascii") for c in CAMPOS})
    m = limpa(primeira).merge(limpa(segunda), on="codigo", suffixes=("_1", "_2"))
    m = m[m[[f"{c}_2" for c in CAMPOS]].apply(lambda s: s.ne("") & s.ne("nan")).all(axis=1)]
    linhas = []
    for c in CAMPOS:
        a, b = m[f"{c}_1"], m[f"{c}_2"]
        linhas.append({"campo": c, "mapas": len(m), "concordancia": float((a == b).mean()) if len(m) else np.nan,
                       "kappa": float(cohen_kappa_score(a, b)) if len(m) and (a.nunique() > 1 or b.nunique() > 1) else np.nan})
    return pd.DataFrame(linhas)


def acerto_ia_x_pixels(rotulos, extracao, amostra, px):
    """Contra os mesmos rótulos à mão: acerto da IA e dos pixels (traduzidos para o esquema) em variedade e repetição."""
    ref = px[px["data"].eq(DATAS[0])]
    r = rotulos.assign(**{c: rotulos[c].astype(str).str.strip() for c in CAMPOS})
    m = (r.merge(extracao[["codigo", *CAMPOS]], on="codigo", suffixes=("_mao", "_ia"))
          .merge(amostra[["codigo", "user_id"]], on="codigo").merge(ref, on="user_id"))
    cat = categorias_pixel(m, ref)
    linhas = []
    for c in ["variedade_rotas", "repeticao"]:
        ia, pix = m[f"{c}_mao"] == m[f"{c}_ia"], m[f"{c}_mao"] == cat[c]
        linhas.append({"campo": c, "mapas": len(m), "acerto_ia": float(ia.mean()), "acerto_pixels": float(pix.mean()),
                       "so_ia_acerta": int((ia & ~pix).sum()), "so_pixels_acertam": int((~ia & pix).sum()),
                       "p_mcnemar": mcnemar_exato(int((ia & ~pix).sum()), int((~ia & pix).sum()))})
    linhas.append({"campo": "ambiente", "mapas": len(m), "acerto_ia": float((m["ambiente_mao"] == m["ambiente_ia"]).mean()),
                   "acerto_pixels": np.nan})
    out = pd.DataFrame(linhas)
    for fonte in ["ia", "pixels"]:
        ic = [ic_wilson(round(a * n), n) if pd.notna(a) else (np.nan, np.nan)
              for a, n in zip(out[f"acerto_{fonte}"], out["mapas"])]
        out[f"ic95_{fonte}_inf"], out[f"ic95_{fonte}_sup"] = zip(*ic)
    return out


def concordancia_pixels(amostra, extracao, px):
    ref = px[px["data"].eq(DATAS[0])]
    m = amostra.merge(extracao, on="codigo").merge(ref, on="user_id")
    cat = categorias_pixel(m, ref)
    return pd.DataFrame([{"campo": c, "mapas": len(m), "concordancia": float((m[c] == cat[c]).mean())}
                         for c in ["variedade_rotas", "repeticao"]])


def custo(extracao, n_mapas_total, preco_entrada, preco_saida, cambio, cobrado=CUSTO_COBRADO_RS):
    tok_in, tok_out = extracao["tokens_entrada"].sum(), extracao["tokens_saida"].sum()
    por_mapa = (tok_in * preco_entrada + tok_out * preco_saida) / 1e6 * cambio / len(extracao)
    return pd.DataFrame([{"mapas_lidos": len(extracao), "chamadas": int(extracao["chamada"].nunique()),
                          "tokens_entrada": tok_in, "tokens_saida": tok_out,
                          "custo_projetado_por_mapa_rs": por_mapa,
                          "custo_projetado_todos_os_mapas_rs": por_mapa * n_mapas_total,
                          "custo_cobrado_rs": cobrado}])


# ---------------------------------------------------------------- valor para a previsão

VARIAVEIS_PIXEL = ["rota_pct", "calor_medio", "calor_p90", "trechos", "espalhamento"]


def comparar_modelos(px, dobras=5, semente=42):
    """Coorte de 31/07: validação cruzada estratificada do XGBoost (parâmetros do notebook 04), com e sem pixels."""
    import xgboost as xgb
    from sklearn.metrics import average_precision_score, roc_auc_score
    from sklearn.model_selection import StratifiedKFold
    import modelo_saida as ms

    df = ms.coorte(DATAS[0])
    v = px[px["data"].eq(DATAS[0])].set_index("user_id")[VARIAVEIS_PIXEL]
    df = df.join(v.add_prefix("mapa_"))
    df["mapa_tem"] = df["mapa_rota_pct"].notna()
    df[[f"mapa_{c}" for c in VARIAVEIS_PIXEL]] = df[[f"mapa_{c}" for c in VARIAVEIS_PIXEL]].fillna(0)
    novas = [c for c in df.columns if c.startswith("mapa_")]
    y = df["saiu_60d"].astype(int).to_numpy()
    dificil = (~df["renovacao_desligada"] & (df["plano"].ne("anual") | df["renova_60d"])).to_numpy()
    params = dict(n_estimators=400, max_depth=4, learning_rate=0.03, subsample=0.8, colsample_bytree=0.8,
                  min_child_weight=5, eval_metric="aucpr", tree_method="hist", random_state=semente, n_jobs=1)
    linhas = []
    for nome, fora in [("sem variáveis do mapa", novas), ("com variáveis do mapa", [])]:
        d = df.drop(columns=fora)
        prep = ms.ajustar_preprocessamento(d)
        X = ms.aplicar_preprocessamento(d, prep).to_numpy()
        for k, (tr, te) in enumerate(StratifiedKFold(dobras, shuffle=True, random_state=semente).split(X, y)):
            s = xgb.XGBClassifier(**params).fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]
            dt = dificil[te]
            linhas.append({"modelo": nome, "dobra": k + 1, "auc_roc": roc_auc_score(y[te], s),
                           "auc_pr": average_precision_score(y[te], s),
                           "auc_roc_grupo_dificil": roc_auc_score(y[te][dt], s[dt])})
    r = pd.DataFrame(linhas)
    return r.groupby("modelo")[["auc_roc", "auc_pr", "auc_roc_grupo_dificil"]].agg(["mean", "std"]), r


# ---------------------------------------------------------------- linha de comando

def main(acao):
    medidas_arq, amostra_arq = PROC / "medidas_mapas.csv", PROC / "amostra_mapas.csv"
    rotulos_arq, cache = PROC / "rotulagem_mapas.csv", PROC / "extracao_imagens.csv"
    segunda_arq = PROC / "rotulagem_mapas_segunda.csv"      # a planilha devolvida pelo segundo rotulador
    if acao == "pixels":
        px = pd.concat([medir_pasta(d) for d in DATAS], ignore_index=True)
        PROC.mkdir(parents=True, exist_ok=True)
        px.to_csv(medidas_arq, index=False)
        SAIDA.mkdir(parents=True, exist_ok=True)
        resumo = px.groupby("data")[VARIAVEIS_PIXEL].describe().T.round(4)
        resumo.to_csv(SAIDA / "medidas_resumo.csv")
        print(px.groupby("data").size().to_string(), "\n", resumo.to_string())
    elif acao == "amostra":
        if amostra_arq.is_file():
            sys.exit(f"{amostra_arq.name} já existe; apague-a para sortear de novo (os rótulos seriam perdidos)")
        a = sortear_amostra(pd.read_csv(medidas_arq))
        a.to_csv(amostra_arq, index=False)
        pasta = PROC / "rotulagem"
        pasta.mkdir(parents=True, exist_ok=True)
        for _, r in a[a["rotular_a_mao"]].iterrows():
            Image.open(MAPAS / DATAS[0] / f"{r['user_id']}.png").convert("RGB").resize((384, 384), Image.NEAREST) \
                 .save(pasta / f"{r['codigo']}.png")
        a.loc[a["rotular_a_mao"], ["codigo"]].assign(**{c: "" for c in CAMPOS}, rotulado_por="") \
         .to_csv(rotulos_arq, index=False, sep=";", encoding="utf-8-sig")
        print(f"amostra: {len(a)} mapas | para rotular: {int(a['rotular_a_mao'].sum())} em "
              f"{pasta.relative_to(RAIZ)} e {rotulos_arq.relative_to(RAIZ)}")
    elif acao == "extrair":
        chave = _config("GEMINI_API_KEY")
        if not chave:
            sys.exit("GEMINI_API_KEY não encontrada no ambiente nem no .env")
        extrair(pd.read_csv(amostra_arq), chave, cache)
    elif acao == "avaliar":
        px, a, e = pd.read_csv(medidas_arq), pd.read_csv(amostra_arq), pd.read_csv(cache)
        SAIDA.mkdir(parents=True, exist_ok=True)
        if rotulos_arq.is_file():
            r = pd.read_csv(rotulos_arq, sep=None, engine="python", encoding="utf-8-sig", dtype=str)
            tab = acerto(r, e)
            if tab["mapas"].max() > 0:                       # só grava quando houver mapas rotulados
                tab.round(4).to_csv(SAIDA / "acerto.csv", index=False)
                print(tab.to_string(index=False))
                duas = acerto_ia_x_pixels(r, e, a, px)
                duas.round(4).to_csv(SAIDA / "acerto_ia_x_pixels.csv", index=False)
                print(duas.to_string(index=False))
            else:
                print("rotulagem à mão ainda vazia: acerto não calculado")
        k = concordancia_pixels(a, e, px)
        k.round(4).to_csv(SAIDA / "concordancia_pixels.csv", index=False)
        n_total = int(px["data"].eq(DATAS[0]).sum() + px["data"].eq(DATAS[1]).sum())
        c = custo(e, n_total, TARIFA_USD_1M["entrada"], TARIFA_USD_1M["saida"], CAMBIO_BRL_USD)
        c.to_csv(SAIDA / "custo.csv", index=False)
        print(k.to_string(index=False), "\n", c.T.to_string())
    elif acao == "comparar":
        resumo, dobras = comparar_modelos(pd.read_csv(medidas_arq))
        SAIDA.mkdir(parents=True, exist_ok=True)
        resumo.round(4).to_csv(SAIDA / "comparacao_modelos.csv")
        dobras.round(4).to_csv(SAIDA / "comparacao_modelos_dobras.csv", index=False)
        print(resumo.round(4).to_string())
    elif acao == "concordancia":
        if not segunda_arq.is_file():
            sys.exit(f"falta {segunda_arq.relative_to(RAIZ)}: copie para lá a planilha preenchida da segunda rotulagem")
        ler = lambda a: pd.read_csv(a, sep=None, engine="python", encoding="utf-8-sig", dtype=str)
        k = concordancia_rotuladores(ler(rotulos_arq), ler(segunda_arq))
        SAIDA.mkdir(parents=True, exist_ok=True)
        k.round(4).to_csv(SAIDA / "concordancia_rotuladores.csv", index=False)
        print(k.to_string(index=False))
    else:
        sys.exit("ação: pixels, amostra, extrair, avaliar, comparar ou concordancia")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
