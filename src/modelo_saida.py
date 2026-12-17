"""Modelo de saída em 60 dias: coortes, pré-processamento, modelo salvo e lote de scores.

O notebook 04 treina e avalia; este módulo guarda o que precisa ser igual em todo lugar
(notebook, linha de comando e consumidores):

- `coorte(corte)`: features de `features.py` + variáveis do contrato + resposta em 60 dias;
- `ajustar_preprocessamento` / `aplicar_preprocessamento`: categorias só do treino e ordem fixa das colunas;
- `salvar` / `carregar`: modelo XGBoost (`save_model`) e pré-processamento juntos em `saidas/modelo/`;
- `gerar_lote(corte)`: score de cada ativo com a política de elegibilidade, no contrato descrito em
  `docs/contrato_scores.md`.

Linha de comando (com a `.venv` ativada, na pasta do projeto), depois de executar o notebook 04:

    python src/modelo_saida.py

Grava o lote individual em `dados/processados/` (fora do git): a tabela com `user_id`, para o motor de
decisão, e a visão com códigos pseudonimizados, para o app, com as variáveis já pré-processadas de cada código
(o app roda o XGBoost salvo sobre elas a cada consulta).
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
from calendario import proxima_cobranca  # noqa: E402

PROC = RAIZ / "dados" / "processados"
MODELO = RAIZ / "saidas" / "modelo"
CORTE_DADOS = pd.Timestamp("2026-09-30")
HORIZONTE = 60
FORA = ["corte", "saiu_60d", "segmento", "curtidas_90d"]
ESQUEMA = 1
COLUNAS_LOTE = ["user_id", "plano", "segmento", "score_churn", "renovacao_desligada", "dias_ate_renovacao",
                "renova_60d", "limiar", "elegivel_acao", "elegivel_oferta_paga", "motivo"]


def coorte(corte):
    """Features no corte, dias até a próxima cobrança e saída nos 60 dias seguintes (vazia se passa de 30/09)."""
    from features import montar_features, ativos_no_corte
    ref = pd.Timestamp(corte)
    f = montar_features(corte)
    base = ativos_no_corte(corte).set_index("user_id")
    assert base.index.is_unique and f.index.sort_values().equals(base.index.sort_values())
    inicio, fim = base["inicio_pago"].reindex(f.index), base["fim"].reindex(f.index)
    anual = f["plano"].eq("anual")
    f["dias_ate_renovacao"] = [(proxima_cobranca(d, ref, a) - ref).days for d, a in zip(inicio, anual)]
    f["renova_60d"] = f["dias_ate_renovacao"] <= HORIZONTE
    limite = ref + pd.Timedelta(days=HORIZONTE)
    f["saiu_60d"] = fim.notna() & (fim <= limite) if limite <= CORTE_DADOS else np.nan
    return f


def _categorica(s):
    return s.dtype == object or str(s.dtype) in ("category", "string")


def ajustar_preprocessamento(treino):
    """Colunas, tipos e categorias vistos no treino, na ordem que o modelo recebe."""
    base = [c for c in treino.columns if c not in FORA]
    cats = [c for c in base if _categorica(treino[c])]
    bools = [c for c in base if treino[c].dtype == bool]
    niveis = {k: sorted(treino[k].dropna().astype(str).unique()) for k in cats}
    colunas = [c for c in base if c not in cats] + [f"{k}_{v}" for k in cats for v in niveis[k]]
    return {"colunas_base": base, "categoricas": cats, "booleanas": bools, "niveis": niveis, "colunas": colunas}


def categorias_novas(df, prep):
    """Linhas com categoria que não existe no treino, por coluna (viram zeros na codificação)."""
    return {k: int((df[k].notna() & ~df[k].astype("string").isin(prep["niveis"][k])).sum()) for k in prep["categoricas"]}


def aplicar_preprocessamento(df, prep):
    """Matriz do modelo: booleanos em 0/1 e one-hot com as categorias do treino; categoria nova vira zeros."""
    X = df[prep["colunas_base"]].copy()
    X[prep["booleanas"]] = X[prep["booleanas"]].astype(int)
    for k in prep["categoricas"]:
        X[k] = pd.Categorical(X[k].astype("string").astype(object), categories=prep["niveis"][k])
    X = pd.get_dummies(X, columns=prep["categoricas"], dtype=int)
    assert list(X.columns) == prep["colunas"], "colunas fora da ordem do treino"
    return X.astype(float)


def salvar(modelo, prep, politica, pasta=MODELO):
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    modelo.save_model(pasta / "modelo_saida_xgb.json")
    (pasta / "preprocessamento.json").write_text(json.dumps(prep, ensure_ascii=False, indent=1), encoding="utf-8")
    (pasta / "politica.json").write_text(json.dumps(politica, ensure_ascii=False, indent=1), encoding="utf-8")


def carregar(pasta=MODELO):
    import xgboost as xgb
    pasta = Path(pasta)
    modelo = xgb.XGBClassifier()
    modelo.load_model(pasta / "modelo_saida_xgb.json")
    prep = json.loads((pasta / "preprocessamento.json").read_text(encoding="utf-8"))
    politica = json.loads((pasta / "politica.json").read_text(encoding="utf-8"))
    return modelo, prep, politica


def aplicar_politica(lote, politica):
    """Elegibilidade pela política de retenção (`politica.json`).

    - `elegivel_acao`: plano com efeito comprovado na campanha de agosto (mensal) e renovação ligada.
    - `elegivel_oferta_paga`: elegível à ação e score no limiar do plano ou acima.
    Quem já desligou a renovação e os planos sem limiar (anual) nunca são elegíveis à oferta paga:
    a campanha não mostrou efeito nesses grupos.
    """
    limiar = lote["plano"].map(politica["limiar"]).astype(float)
    ligada = ~lote["renovacao_desligada"].astype(bool)
    acao = limiar.notna() & ligada
    paga = acao & (lote["score_churn"] >= limiar)
    motivo = np.select(
        [limiar.isna(), ~ligada, ~paga],
        ["plano sem efeito comprovado", "renovação já desligada", "abaixo do limiar: só ação sem oferta paga"],
        "elegível à oferta paga")
    return lote.assign(limiar=limiar, elegivel_acao=acao.astype(bool), elegivel_oferta_paga=paga.astype(bool), motivo=motivo)


def validar_lote(lote, n_esperado=None):
    """Confere o contrato: colunas, unicidade, cobertura, faixa do score e nenhum anual elegível."""
    assert list(lote.columns) == COLUNAS_LOTE, f"colunas diferentes do contrato: {list(lote.columns)}"
    assert lote["user_id"].is_unique, "user_id repetido"
    if n_esperado is not None:
        assert len(lote) == n_esperado, f"{len(lote)} linhas, esperado {n_esperado}"
    assert lote["score_churn"].between(0, 1).all() and lote["score_churn"].notna().all()
    assert set(lote["plano"]) <= {"mensal", "anual"}
    assert not (lote["elegivel_oferta_paga"] & lote["plano"].eq("anual")).any(), "anual elegível a oferta paga"
    assert not (lote["elegivel_oferta_paga"] & lote["renovacao_desligada"]).any(), "renovação desligada elegível"
    assert not (lote["elegivel_oferta_paga"] & ~lote["elegivel_acao"]).any()
    assert lote["segmento"].notna().all()
    return True


def visao_app(lote, meta):
    """Visão para o app: códigos pseudonimizados (CASO-00001 = maior score), sem user_id."""
    v = lote.sort_values(["score_churn", "user_id"], ascending=[False, True]).reset_index(drop=True)
    codigos = [f"CASO-{i + 1:05d}" for i in range(len(v))]
    perfis = [{"codigo": c, "segmento": r.segmento, "plano": r.plano, "score": round(float(r.score_churn), 6),
               "limiar": None if pd.isna(r.limiar) else float(r.limiar),
               "renovacao_desligada": bool(r.renovacao_desligada), "elegivel_acao": bool(r.elegivel_acao),
               "elegivel_oferta_paga": bool(r.elegivel_oferta_paga)}
              for c, r in zip(codigos, v.itertuples())]
    return {**meta, "perfis": perfis}, pd.DataFrame({"codigo": codigos, "user_id": v["user_id"]})


def _commit():
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=RAIZ, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def gerar_lote(corte="2026-09-30", pasta=MODELO, segmentos=None, df=None):
    """Score de cada ativo no corte com o modelo e o pré-processamento salvos, e a política de elegibilidade."""
    modelo, prep, politica = carregar(pasta)
    df = coorte(corte) if df is None else df
    if segmentos is None:
        segmentos = pd.read_parquet(PROC / f"segmentos_corte_{pd.Timestamp(corte):%Y-%m-%d}.parquet")["segmento"]
    X = aplicar_preprocessamento(df, prep)
    lote = pd.DataFrame({
        "user_id": df.index.astype(str), "plano": df["plano"].to_numpy(),
        "segmento": pd.Series(segmentos).reindex(df.index).astype(str).to_numpy(),
        "score_churn": modelo.predict_proba(X)[:, 1].astype(float),
        "renovacao_desligada": df["renovacao_desligada"].astype(bool).to_numpy(),
        "dias_ate_renovacao": df["dias_ate_renovacao"].astype(int).to_numpy(),
        "renova_60d": df["renova_60d"].astype(bool).to_numpy()})
    lote = aplicar_politica(lote, politica)[COLUNAS_LOTE]
    meta = {"esquema": ESQUEMA, "modelo": "XGBoost", "commit": _commit(), "corte": f"{pd.Timestamp(corte):%Y-%m-%d}",
            "horizonte_dias": HORIZONTE, "politica": politica["nome"]}
    return lote, meta


def variaveis_app(X, chave):
    """Matriz do modelo indexada pelo código do app (sem user_id), na ordem da chave."""
    X = X.set_axis(X.index.astype(str))
    assert chave["user_id"].isin(X.index).all(), "código do app sem variáveis do modelo"
    v = X.loc[chave["user_id"]]          # ausentes ficam ausentes: o XGBoost trata o valor faltante
    return v.set_axis(chave["codigo"].to_numpy()).rename_axis("codigo")


def gravar(lote, meta, pasta=PROC, variaveis=None):
    """Grava o lote (com user_id), os metadados, a visão do app (códigos) e a chave código → user_id.

    Com `variaveis` (a matriz do modelo no corte, indexada por user_id), grava também as variáveis por código.
    """
    pasta = Path(pasta)
    app, chave = visao_app(lote, meta)
    pasta.mkdir(parents=True, exist_ok=True)
    nome = f"corte_{meta['corte']}"
    lote.to_parquet(pasta / f"scores_{nome}.parquet", index=False)
    (pasta / f"scores_{nome}.meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    (pasta / f"app_scores_{nome}.json").write_text(json.dumps(app, ensure_ascii=False), encoding="utf-8")
    chave.to_parquet(pasta / f"app_chave_{nome}.parquet", index=False)
    arquivos = [f"scores_{nome}.parquet", f"scores_{nome}.meta.json", f"app_scores_{nome}.json", f"app_chave_{nome}.parquet"]
    if variaveis is not None:
        variaveis_app(variaveis, chave).to_parquet(pasta / f"app_variaveis_{nome}.parquet")
        arquivos.append(f"app_variaveis_{nome}.parquet")
    return arquivos


def main():
    corte = "2026-09-30"
    df = coorte(corte)
    lote, meta = gerar_lote(corte, df=df)
    validar_lote(lote, n_esperado=14753)
    _, prep, _ = carregar()
    arquivos = gravar(lote, meta, variaveis=aplicar_preprocessamento(df, prep))
    print(f"{len(lote)} ativos em {meta['corte']} | commit {meta['commit']}")
    print(lote.groupby(["plano", "motivo"]).size().to_string())
    print(f"gravado em {PROC.relative_to(RAIZ)}:", ", ".join(arquivos))


if __name__ == "__main__":
    main()
