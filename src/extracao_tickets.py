"""Extração com IA generativa da primeira mensagem dos chamados de suporte (objetivo 5 do enunciado).

O texto do cliente vira três campos com nome e formato combinados antes (ESQUEMA). A extração é conferida
contra uma amostra rotulada à mão, com acerto por campo e custo por assinante, e as variáveis entram no
modelo de saída para medir se melhoram a previsão o bastante para pagar o custo.

Uso, na raiz do projeto (com a .venv ativada), em ordem:

    python src/extracao_tickets.py amostra    # sorteia 100 textos e grava a planilha de rotulagem
    python src/extracao_tickets.py extrair    # chama o Gemini (GEMINI_API_KEY no .env) para cada texto distinto
    python src/extracao_tickets.py avaliar    # acerto contra os rótulos, custo e concordância com o atendente
    python src/extracao_tickets.py comparar   # modelo de saída com e sem as variáveis extraídas
    python src/extracao_tickets.py segunda    # 30 textos da amostra para uma segunda rotulagem cega
    python src/extracao_tickets.py concordancia  # concordância e kappa entre as duas rotulagens

Lê dados/brutos/tickets_suporte.csv sem alterar. Textos e rótulos ficam em dados/processados/extracao/
(fora do git); em saidas/extracao/ ficam só agregados.
"""
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
BRUTOS = RAIZ / "dados" / "brutos"
PROC = RAIZ / "dados" / "processados" / "extracao"
SAIDA = RAIZ / "saidas" / "extracao"

MODELO_GEMINI = "gemini-3.1-flash-lite"          # o mesmo do app (PR #9)
URL_GEMINI = f"https://generativelanguage.googleapis.com/v1beta/models/{MODELO_GEMINI}:generateContent"
POR_CHAMADA = 20                                 # textos por chamada à API
JANELA_DIAS = 90                                 # mesma janela das features (src/features.py)
# Tarifa do gemini-3.1-flash-lite, nível padrão, em US$ por milhão de tokens (ai.google.dev/gemini-api/docs/pricing,
# consultada em 16/12/2026; a saída inclui os tokens de raciocínio) e câmbio de 11/12/2026 (R$ 5,74). O .env pode trocar.
TARIFA_USD_1M = {"entrada": 0.25, "saida": 1.50}
CAMBIO_BRL_USD = 5.74
CUSTO_COBRADO_RS = 0.0         # a chave usada é do nível gratuito (confirmado por Beatriz em 16/12/2026)
SEP_PLANILHA = ";"                               # o Excel em português abre CSV separado por ponto e vírgula

ESQUEMA = {
    "motivo": {
        "cobranca": "pagamento, cobrança duplicada ou recusada, Pix, cartão, estorno",
        "tecnico": "falha do app ou do registro: GPS, rota, distância, travamento, relógio que não sincroniza",
        "conta": "acesso à conta: senha, login, e-mail de recuperação",
        "conteudo": "aulas, planos e treinos oferecidos: repetição, falta de opção, pedido de conteúdo",
        "preco_plano": "preço, reajuste, diferença entre planos, troca de plano",
        "cancelamento": "pedido ou dúvida sobre cancelar a assinatura",
        "outro": "nenhum dos anteriores",
    },
    "intencao_cancelar": {
        "sim": "o cliente diz que quer cancelar, sair ou não renovar",
        "nao": "não diz isso",
    },
    "tom": {
        "negativo": "reclamação, irritação ou frustração",
        "neutro": "pergunta ou pedido sem queixa",
    },
}
CAMPOS = list(ESQUEMA)
# categoria do atendente -> motivo do esquema, para medir a concordância ("duvida_geral" não tem equivalente e fica fora)
ATENDENTE = {"cobranca": "cobranca", "tecnico": "tecnico", "conta": "conta", "conteudo": "conteudo",
             "cancelamento": "cancelamento"}

INSTRUCAO = (
    "Você classifica a primeira mensagem de clientes ao suporte da Vitaliza, um app de assinatura para quem treina. "
    "Para cada mensagem, devolva exatamente um valor por campo, escolhido da lista. Não invente valores. "
    "Use o sentido da mensagem, mesmo com erro de digitação.\n\n"
    + "\n".join(f"{campo}:\n" + "\n".join(f"- {v}: {d}" for v, d in valores.items())
                for campo, valores in ESQUEMA.items())
)


# Dados pessoais mascarados antes de qualquer envio externo. Em 16/12/2026, nenhum dos 4.422 textos tinha e-mail,
# telefone, CPF, link ou dígito (saidas/extracao/privacidade.csv); a máscara é a barreira para dados futuros.
MASCARAS = [
    ("email", r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "[email]"),
    ("link", r"(?:https?://|www\.)\S+", "[link]"),
    ("cpf", r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b", "[documento]"),
    ("telefone", r"(?:\+?55\s?)?\(?\d{2}\)?\s?9?\d{4}[-\s]?\d{4}\b", "[telefone]"),
    ("numero", r"\d{4,}", "[numero]"),
]


def mascarar(texto):
    """Troca e-mail, link, CPF, telefone e números longos por marcadores. Nomes próprios não são detectados."""
    for _, padrao, marcador in MASCARAS:
        texto = re.sub(padrao, marcador, texto, flags=re.IGNORECASE)
    return texto


def varredura_privacidade(t):
    """Quantos textos têm cada tipo de dado pessoal, antes da máscara."""
    x = t["texto_cliente"].astype(str)
    linhas = [{"tipo": nome, "textos": int(x.str.contains(padrao, regex=True, case=False).sum())} for nome, padrao, _ in MASCARAS]
    linhas.append({"tipo": "qualquer dígito", "textos": int(x.str.contains(r"\d", regex=True).sum())})
    return pd.DataFrame(linhas).assign(total_textos=len(x))


def normalizar(texto):
    return re.sub(r"\s+", " ", str(texto).strip().lower())


def id_texto(texto):
    return hashlib.sha1(normalizar(texto).encode("utf-8")).hexdigest()[:10]


def carregar_tickets():
    t = pd.read_csv(BRUTOS / "tickets_suporte.csv")
    t["t"] = pd.to_datetime(t["aberto_em"])
    t["id_texto"] = t["texto_cliente"].map(id_texto)
    return t


def textos_distintos(t):
    return (t.assign(texto=t["texto_cliente"].map(normalizar))
             .groupby("id_texto").agg(texto=("texto", "first"), chamados=("ticket_id", "size"),
                                      categoria=("categoria_atendente", lambda s: s.mode().iat[0]))
             .reset_index())


# ---------------------------------------------------------------- amostra rotulada à mão

def sortear_amostra(t, n=100, semente=42):
    """n textos distintos, proporcionais à categoria mais frequente do atendente. A categoria não vai para a planilha."""
    d = textos_distintos(t)
    rng = np.random.default_rng(semente)
    partes = [g.iloc[rng.permutation(len(g))[: max(1, round(n * len(g) / len(d)))]] for _, g in d.groupby("categoria")]
    amostra = pd.concat(partes).head(n).sample(frac=1, random_state=semente)
    return amostra[["id_texto", "texto"]].assign(**{c: "" for c in CAMPOS}, rotulado_por="")


# ---------------------------------------------------------------- chamada ao Gemini

def _config(nome, arquivo=RAIZ / ".env"):
    """Valor de uma variável do ambiente ou do .env. O valor nunca é impresso."""
    if os.environ.get(nome):
        return os.environ[nome]
    if arquivo.is_file():
        for linha in arquivo.read_text(encoding="utf-8-sig").splitlines():
            chave, sep, valor = linha.partition("=")
            if sep and chave.strip() == nome:
                return valor.strip().strip("'\"")
    return None


def _esquema_resposta():
    item = {"type": "OBJECT", "properties": {"id": {"type": "STRING"},
                                             **{c: {"type": "STRING", "enum": list(v)} for c, v in ESQUEMA.items()}},
            "required": ["id", *CAMPOS]}
    return {"type": "ARRAY", "items": item}


def validar_resposta(itens, ids):
    """Confere que cada id voltou uma vez, com valores do esquema."""
    df = pd.DataFrame(itens)
    if sorted(df.get("id", pd.Series(dtype=str))) != sorted(ids):
        raise ValueError("a resposta não traz exatamente os ids enviados")
    for campo, valores in ESQUEMA.items():
        if not df[campo].isin(list(valores)).all():
            raise ValueError(f"valor fora do esquema em {campo}")
    return df.rename(columns={"id": "id_texto"})[["id_texto", *CAMPOS]]


def classificar(lote, chave, abrir=urllib.request.urlopen):
    """Uma chamada para um lote de textos (DataFrame com id_texto e texto). Devolve campos e tokens.

    Vai para a API só a posição no lote e o texto mascarado; o id_texto (hash do texto) fica deste lado.
    """
    posicoes = [str(k + 1) for k in range(len(lote))]
    entrada = json.dumps([{"id": p, "texto": mascarar(x)} for p, x in zip(posicoes, lote["texto"])], ensure_ascii=False)
    payload = {"systemInstruction": {"parts": [{"text": INSTRUCAO}]},
               "contents": [{"role": "user", "parts": [{"text": entrada}]}],
               "generationConfig": {"responseMimeType": "application/json", "responseSchema": _esquema_resposta(),
                                    "temperature": 0}}
    req = urllib.request.Request(URL_GEMINI, data=json.dumps(payload).encode("utf-8"), method="POST",
                                 headers={"x-goog-api-key": chave, "Content-Type": "application/json"})
    with abrir(req, timeout=60) as resposta:
        data = json.load(resposta)
    texto = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"] if not p.get("thought"))
    uso = data.get("usageMetadata", {})
    tokens = {"entrada": uso.get("promptTokenCount", 0),
              "saida": uso.get("candidatesTokenCount", 0) + uso.get("thoughtsTokenCount", 0)}
    campos = validar_resposta(json.loads(texto), posicoes)
    campos["id_texto"] = campos["id_texto"].map(dict(zip(posicoes, lote["id_texto"])))
    return campos, tokens


def _com_espera(funcao, tentativas=5, espera=30.0):
    """Repete a chamada quando a API responde 429 (limite por minuto) ou 5xx (instabilidade), esperando cada vez mais."""
    for k in range(tentativas):
        try:
            return funcao()
        except urllib.error.HTTPError as erro:
            if erro.code not in (429, 500, 502, 503, 504) or k == tentativas - 1:
                raise
            print(f"API respondeu {erro.code}: nova tentativa em {espera * (k + 1):.0f} s")
            time.sleep(espera * (k + 1))


def extrair(t, chave, cache=PROC / "extracao_tickets.csv", abrir=urllib.request.urlopen, espera=30.0):
    """Extrai os textos distintos que ainda não estão no cache. Grava campos e tokens por chamada."""
    d = textos_distintos(t)
    feito = pd.read_csv(cache) if cache.is_file() else pd.DataFrame(columns=["id_texto", *CAMPOS, "chamada",
                                                                            "tokens_entrada", "tokens_saida"])
    falta = d[~d["id_texto"].isin(feito["id_texto"])]
    print(f"textos distintos: {len(d)} | já extraídos: {len(d) - len(falta)} | a extrair: {len(falta)}")
    proxima = int(feito["chamada"].max()) + 1 if len(feito) else 1
    for k in range(0, len(falta), POR_CHAMADA):
        lote = falta.iloc[k: k + POR_CHAMADA]
        campos, tokens = _com_espera(lambda: classificar(lote, chave, abrir), espera=espera)
        campos = campos.assign(chamada=proxima, tokens_entrada=tokens["entrada"] / len(lote),
                               tokens_saida=tokens["saida"] / len(lote))
        feito = campos if feito.empty else pd.concat([feito, campos], ignore_index=True)
        cache.parent.mkdir(parents=True, exist_ok=True)
        feito.to_csv(cache, index=False)                         # grava a cada chamada: uma falha não perde o resto
        proxima += 1
    return feito


# ---------------------------------------------------------------- acerto, custo e concordância

def ler_rotulos(planilha):
    """Planilha de rotulagem salva pelo Excel: ponto e vírgula; aceita vírgula se for salva assim.

    O id é recalculado a partir do texto: o Excel pode converter um id como 355e116... em notação científica.
    """
    r = pd.read_csv(planilha, sep=None, engine="python", encoding="utf-8-sig", dtype=str)
    if set(["texto", *CAMPOS]) - set(r.columns):
        raise ValueError(f"colunas esperadas na planilha: id_texto, texto, {', '.join(CAMPOS)}, rotulado_por")
    return r.assign(id_texto=r["texto"].map(id_texto))


def acerto(rotulos, extracao):
    """Acerto por campo nos textos rotulados à mão (só linhas com os três campos preenchidos).

    Com duas referências: o acerto de quem respondesse sempre a classe mais comum da rotulagem (classe_majoritaria)
    e o kappa de Cohen, que desconta o acerto esperado ao acaso.
    """
    from sklearn.metrics import cohen_kappa_score
    r = rotulos.dropna(subset=CAMPOS)
    r = r[r[CAMPOS].astype(str).apply(lambda s: s.str.strip().ne("")).all(axis=1)]
    m = r.merge(extracao[["id_texto", *CAMPOS]], on="id_texto", suffixes=("_mao", "_ia"))
    linhas = []
    for c in CAMPOS:
        a, b = m[f"{c}_mao"].astype(str).str.strip(), m[f"{c}_ia"].astype(str)
        linhas.append({"campo": c, "textos": len(m), "acerto": float((a == b).mean()) if len(m) else np.nan,
                       "classe_majoritaria": float(a.value_counts(normalize=True).iloc[0]) if len(m) else np.nan,
                       "kappa": float(cohen_kappa_score(a, b)) if len(m) and (a.nunique() > 1 or b.nunique() > 1) else np.nan})
    return pd.DataFrame(linhas), m


def custo(extracao, t, preco_entrada=None, preco_saida=None, cambio=None, ativos=14753, cobrado=None):
    """Tokens e custo: por texto distinto, por chamado e por assinante. Sem preço informado, o custo fica vazio.

    custo_projetado_rs = tokens medidos × tarifa paga × câmbio (o que custaria em produção);
    custo_cobrado_rs = o que a conta do Google cobrou de fato (VITALIZA_CUSTO_COBRADO_RS; zero no nível gratuito).
    """
    tok_in, tok_out = extracao["tokens_entrada"].sum(), extracao["tokens_saida"].sum()
    reais = (tok_in * preco_entrada + tok_out * preco_saida) / 1e6 * cambio if None not in (preco_entrada, preco_saida, cambio) else np.nan
    return pd.DataFrame([{"chamadas": int(extracao["chamada"].nunique()), "textos_distintos": len(extracao),
                          "chamados": len(t), "assinantes_com_chamado": int(t["user_id"].nunique()),
                          "tokens_entrada": tok_in, "tokens_saida": tok_out, "custo_projetado_rs": reais,
                          "custo_cobrado_rs": np.nan if cobrado is None else float(cobrado),
                          "custo_por_assinante_com_chamado_rs": reais / t["user_id"].nunique(),
                          "custo_por_ativo_rs": reais / ativos}])


def matrizes(t, extracao, rotulos):
    """Contra os mesmos rótulos à mão: matriz de confusão da IA (três campos) e do atendente (motivo),
    e distribuição das classes de cada fonte. Formato longo: fonte, campo, rotulo_mao, classificado, textos."""
    d = textos_distintos(t)[["id_texto", "categoria"]]
    r = rotulos[["id_texto", *CAMPOS]].apply(lambda c: c.astype(str).str.strip())
    m = r.merge(extracao[["id_texto", *CAMPOS]], on="id_texto", suffixes=("_mao", "_ia")).merge(d, on="id_texto")
    m["motivo_atendente"] = m["categoria"].map(ATENDENTE).fillna("sem_equivalente (" + m["categoria"] + ")")
    blocos = [m.groupby([f"{c}_mao", f"{c}_ia"]).size().rename("textos").reset_index()
               .set_axis(["rotulo_mao", "classificado", "textos"], axis=1).assign(fonte="ia", campo=c) for c in CAMPOS]
    blocos.append(m.groupby(["motivo_mao", "motivo_atendente"]).size().rename("textos").reset_index()
                  .set_axis(["rotulo_mao", "classificado", "textos"], axis=1).assign(fonte="atendente", campo="motivo"))
    confusao = pd.concat(blocos)[["fonte", "campo", "rotulo_mao", "classificado", "textos"]]
    dist = pd.concat([
        m["motivo_mao"].value_counts().rename("textos").rename_axis("classe").reset_index().assign(fonte="mão (amostra)"),
        m["motivo_ia"].value_counts().rename("textos").rename_axis("classe").reset_index().assign(fonte="IA (amostra)"),
        m["motivo_atendente"].value_counts().rename("textos").rename_axis("classe").reset_index().assign(fonte="atendente (amostra)"),
        extracao["motivo"].value_counts().rename("textos").rename_axis("classe").reset_index().assign(fonte="IA (301 textos)"),
    ])[["fonte", "classe", "textos"]]
    from sklearn.metrics import cohen_kappa_score
    certo = m["motivo_mao"] == m["motivo_atendente"]
    com_equivalente = ~m["motivo_atendente"].str.startswith("sem_equivalente")
    acerto_atendente = {"todos": float(certo.mean()), "fora_duvida_geral": float(certo[com_equivalente].mean()),
                        "kappa": float(cohen_kappa_score(m["motivo_mao"], m["motivo_atendente"])),
                        "kappa_ia": float(cohen_kappa_score(m["motivo_mao"], m["motivo_ia"]))}
    return confusao, dist, acerto_atendente


def acerto_por_classe(confusao):
    """Da matriz de confusão: em cada classe da rotulagem à mão, quantos textos cada fonte acertou."""
    c = confusao.assign(acertos=confusao["textos"].where(confusao["rotulo_mao"] == confusao["classificado"], 0))
    t = c.groupby(["fonte", "campo", "rotulo_mao"])[["textos", "acertos"]].sum().reset_index()
    return t.assign(acerto=(t["acertos"] / t["textos"]).round(4))


def segunda_amostra(rotulos, n=30, semente=7):
    """n textos da amostra já rotulada, para uma segunda rotulagem cega: só id e texto, sem rótulos nem IA."""
    feitos = rotulos.dropna(subset=CAMPOS)
    feitos = feitos[feitos[CAMPOS].astype(str).apply(lambda s: s.str.strip().ne("")).all(axis=1)]
    escolha = feitos.sample(n=min(n, len(feitos)), random_state=semente)
    return escolha[["id_texto", "texto"]].assign(**{c: "" for c in CAMPOS}, rotulado_por="").reset_index(drop=True)


def concordancia_rotuladores(primeira, segunda):
    """Concordância bruta e kappa de Cohen por campo, nos textos rotulados pelas duas pessoas."""
    from sklearn.metrics import cohen_kappa_score
    limpa = lambda r: r.assign(**{c: r[c].astype(str).str.strip() for c in CAMPOS})
    m = limpa(primeira).merge(limpa(segunda), on="id_texto", suffixes=("_1", "_2"))
    m = m[m[[f"{c}_2" for c in CAMPOS]].apply(lambda s: s.ne("") & s.ne("nan")).all(axis=1)]
    linhas = []
    for c in CAMPOS:
        a, b = m[f"{c}_1"], m[f"{c}_2"]
        linhas.append({"campo": c, "textos": len(m), "concordancia": float((a == b).mean()) if len(m) else float("nan"),
                       "kappa": float(cohen_kappa_score(a, b)) if len(m) and (a.nunique() > 1 or b.nunique() > 1) else float("nan")})
    return pd.DataFrame(linhas)


def concordancia_atendente(t, extracao, rotulos=None):
    """Quanto a categoria do atendente bate com o motivo extraído (e com o rótulo à mão, quando houver)."""
    m = t.merge(extracao[["id_texto", "motivo"]], on="id_texto")
    m["atendente"] = m["categoria_atendente"].map(ATENDENTE)
    m = m[m["atendente"].notna()]
    out = [{"comparacao": "atendente x IA (chamados fora de duvida_geral)", "chamados": len(m),
            "concordancia": float((m["atendente"] == m["motivo"]).mean())}]
    if rotulos is not None and len(rotulos):
        r = m.merge(rotulos[["id_texto", "motivo"]].rename(columns={"motivo": "mao"}), on="id_texto")
        out.append({"comparacao": "atendente x mão (chamados com texto rotulado)", "chamados": len(r),
                    "concordancia": float((r["atendente"] == r["mao"].astype(str).str.strip()).mean())})
    return pd.DataFrame(out)


# ---------------------------------------------------------------- variáveis e comparação de modelos

def variaveis_por_corte(t, extracao, corte, ids, janela_dias=JANELA_DIAS):
    """Por assinante, nos chamados abertos nos 90 dias até o fim do dia do corte: contagem por motivo extraído,
    se pediu para cancelar e quantos tiveram tom negativo."""
    fim = pd.Timestamp(corte) + pd.Timedelta(days=1)
    j = t[(t["t"] >= fim - pd.Timedelta(days=janela_dias)) & (t["t"] < fim) & t["user_id"].isin(ids)]
    j = j.merge(extracao[["id_texto", *CAMPOS]], on="id_texto", how="left")
    v = pd.DataFrame(index=pd.Index(ids, name="user_id"))
    for m in ESQUEMA["motivo"]:
        v[f"ia_{m}_90d"] = j[j["motivo"].eq(m)].groupby("user_id").size().reindex(ids, fill_value=0).to_numpy()
    v["ia_intencao_cancelar_90d"] = j["intencao_cancelar"].eq("sim").groupby(j["user_id"]).any().reindex(ids, fill_value=False).to_numpy()
    v["ia_tom_negativo_90d"] = j[j["tom"].eq("negativo")].groupby("user_id").size().reindex(ids, fill_value=0).to_numpy()
    return v


def comparar_modelos(t, extracao):
    """XGBoost do notebook 04 (mesmas coortes e parâmetros) com e sem as variáveis extraídas, avaliado no teste de julho."""
    import xgboost as xgb
    from sklearn.metrics import average_precision_score, roc_auc_score
    sys.path.insert(0, str(RAIZ / "src"))
    import modelo_saida as ms

    treino, validacao, teste = ["2026-01-31", "2026-02-28", "2026-03-31"], "2026-05-31", "2026-07-31"
    params = dict(max_depth=4, learning_rate=0.03, subsample=0.8, colsample_bytree=0.8, min_child_weight=5,
                  eval_metric="aucpr", tree_method="hist", random_state=42, n_jobs=1)
    D = {c: ms.coorte(c) for c in [*treino, validacao, teste]}
    for c, df in D.items():
        D[c] = df.join(variaveis_por_corte(t, extracao, c, df.index))
    novas = [c for c in D[teste].columns if c.startswith("ia_")]
    resultados = []
    for nome, fora in [("sem variáveis da extração", novas), ("com variáveis da extração", [])]:
        Dn = {c: df.drop(columns=fora) for c, df in D.items()}
        prep = ms.ajustar_preprocessamento(pd.concat([Dn[c] for c in treino]))
        X = {c: ms.aplicar_preprocessamento(Dn[c], prep) for c in Dn}
        y = {c: Dn[c]["saiu_60d"].astype(int).to_numpy() for c in Dn}
        X_tr, y_tr = pd.concat([X[c] for c in treino]), np.concatenate([y[c] for c in treino])
        es = xgb.XGBClassifier(n_estimators=5000, early_stopping_rounds=150, **params).fit(
            X_tr, y_tr, eval_set=[(X[validacao], y[validacao])], verbose=False)
        m = xgb.XGBClassifier(n_estimators=es.best_iteration + 1, **params).fit(X_tr, y_tr, verbose=False)
        s = m.predict_proba(X[teste])[:, 1]
        ligada = ~Dn[teste]["renovacao_desligada"].to_numpy()
        # grupo difícil do notebook 04: renovação ligada e, no anual, renovação nos 60 dias
        dificil = ligada & (Dn[teste]["plano"].ne("anual") | Dn[teste]["renova_60d"]).to_numpy()
        resultados.append({"modelo": nome, "variaveis": len(prep["colunas"]), "arvores": es.best_iteration + 1,
                           "auc_roc": roc_auc_score(y[teste], s), "auc_pr": average_precision_score(y[teste], s),
                           "auc_roc_renovacao_ligada": roc_auc_score(y[teste][ligada], s[ligada]),
                           "auc_roc_grupo_dificil": roc_auc_score(y[teste][dificil], s[dificil]),
                           "auc_pr_grupo_dificil": average_precision_score(y[teste][dificil], s[dificil])})
    return pd.DataFrame(resultados)


# ---------------------------------------------------------------- linha de comando

def main(acao):
    t = carregar_tickets()
    print(f"chamados: {len(t):,} | assinantes: {t['user_id'].nunique():,} | textos distintos: {t['id_texto'].nunique()}"
          .replace(",", "."))
    planilha, cache = PROC / "rotulagem_tickets.csv", PROC / "extracao_tickets.csv"
    segunda = PROC / "rotulagem_segunda.csv"
    if acao == "amostra":
        if planilha.is_file():
            sys.exit(f"{planilha.name} já existe; apague-a para sortear de novo (os rótulos seriam perdidos)")
        PROC.mkdir(parents=True, exist_ok=True)
        sortear_amostra(t).to_csv(planilha, index=False, sep=SEP_PLANILHA, encoding="utf-8-sig")
        print(f"planilha de rotulagem: {planilha.relative_to(RAIZ)} (preencha {', '.join(CAMPOS)} e rotulado_por)")
    elif acao == "extrair":
        chave = _config("GEMINI_API_KEY")
        if not chave:
            sys.exit("GEMINI_API_KEY não encontrada no ambiente nem no .env")
        extrair(t, chave, cache)
    elif acao == "avaliar":
        extracao = pd.read_csv(cache)
        rotulos = ler_rotulos(planilha) if planilha.is_file() else None
        SAIDA.mkdir(parents=True, exist_ok=True)
        if rotulos is not None:
            tab, _ = acerto(rotulos, extracao)
            tab.round(4).to_csv(SAIDA / "acerto.csv", index=False)
            print(tab.to_string(index=False))
        padrao = [TARIFA_USD_1M["entrada"], TARIFA_USD_1M["saida"], CAMBIO_BRL_USD]
        nomes = ("VITALIZA_USD_INPUT_1M", "VITALIZA_USD_OUTPUT_1M", "VITALIZA_BRL_USD")
        precos = [float(_config(k)) if _config(k) else p for k, p in zip(nomes, padrao)]
        c = custo(extracao, t, *precos, cobrado=_config("VITALIZA_CUSTO_COBRADO_RS") or CUSTO_COBRADO_RS)
        c.to_csv(SAIDA / "custo.csv", index=False)
        if rotulos is not None:
            confusao, dist, acerto_at = matrizes(t, extracao, rotulos)
            confusao.to_csv(SAIDA / "matriz_confusao.csv", index=False)
            por_classe = acerto_por_classe(confusao)
            por_classe.to_csv(SAIDA / "acerto_por_classe.csv", index=False)
            print(por_classe[por_classe["campo"].eq("motivo")].to_string(index=False))
            dist.to_csv(SAIDA / "distribuicao_classes.csv", index=False)
            print(f"acerto do atendente no motivo, mesmos textos: {acerto_at['todos']:.0%} "
                  f"({acerto_at['fora_duvida_geral']:.0%} fora de duvida_geral)")
            pd.DataFrame([{"fonte": "ia", "acerto_motivo": tab.set_index("campo").loc["motivo", "acerto"],
                           "kappa_motivo": acerto_at["kappa_ia"]},
                          {"fonte": "atendente", "acerto_motivo": acerto_at["todos"], "kappa_motivo": acerto_at["kappa"]},
                          {"fonte": "atendente, fora de duvida_geral", "acerto_motivo": acerto_at["fora_duvida_geral"],
                           "kappa_motivo": np.nan}]
                         ).round(4).to_csv(SAIDA / "acerto_ia_x_atendente.csv", index=False)
        varredura_privacidade(t).to_csv(SAIDA / "privacidade.csv", index=False)
        k = concordancia_atendente(t, extracao, rotulos)
        k.round(4).to_csv(SAIDA / "concordancia_atendente.csv", index=False)
        print(c.T.to_string(), "\n", k.to_string(index=False))
    elif acao == "segunda":
        if segunda.is_file():
            sys.exit(f"{segunda.name} já existe; apague-a para sortear de novo (os rótulos seriam perdidos)")
        segunda_amostra(ler_rotulos(planilha)).to_csv(segunda, index=False, sep=SEP_PLANILHA, encoding="utf-8-sig")
        print(f"segunda rotulagem: {segunda.relative_to(RAIZ)} (30 textos, sem os rótulos da primeira nem a resposta da IA)")
    elif acao == "concordancia":
        k = concordancia_rotuladores(ler_rotulos(planilha), ler_rotulos(segunda))
        SAIDA.mkdir(parents=True, exist_ok=True)
        k.round(4).to_csv(SAIDA / "concordancia_rotuladores.csv", index=False)
        print(k.round(3).to_string(index=False))
    elif acao == "comparar":
        tab = comparar_modelos(t, pd.read_csv(cache))
        SAIDA.mkdir(parents=True, exist_ok=True)
        tab.round(4).to_csv(SAIDA / "comparacao_modelos.csv", index=False)
        print(tab.round(4).to_string(index=False))
    else:
        sys.exit("ação: amostra, extrair, avaliar, comparar, segunda ou concordancia")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
