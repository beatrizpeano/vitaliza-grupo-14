"""Analise ITT segmentada da campanha de agosto."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import fisher_exact, norm

ROOT = Path(__file__).resolve().parents[1]
BRUTOS = ROOT / "dados/brutos"
PROC = ROOT / "dados/processados"
SAIDA = ROOT / "saidas/uplift"

INICIO = pd.Timestamp("2026-08-10")
FIM = pd.Timestamp("2026-09-30")

c = pd.read_csv(BRUTOS / "campanha_ago26.csv")
p = pd.read_parquet(PROC / "assinaturas_periodos.parquet")
s = pd.read_parquet(
    PROC / "segmentos_corte_2026-08-09.parquet"
)

ativos = p[
    p.inicio_pago.le(INICIO)
    & (p.fim.isna() | p.fim.ge(INICIO))
].copy()

assert ativos.user_id.is_unique
assert c.user_id.is_unique

d = c.merge(
    ativos[["user_id", "plano", "inicio_pago", "fim"]],
    on="user_id", how="left", validate="one_to_one"
)

assert len(d) == len(c)
assert d.plano.notna().all()

d = d.join(s, on="user_id", validate="one_to_one")
d["segmento"] = d.segmento.fillna("Sem segmento")

def renovacao(inicio):
    anos = INICIO.year - inicio.year
    r = inicio + pd.DateOffset(years=anos)
    if r < INICIO:
        r = inicio + pd.DateOffset(years=anos+1)
    return r

d["elegivel"] = (
    d.plano.eq("anual")
    & d.inicio_pago.map(renovacao).between(INICIO, FIM)
)

print("Antes da juncao:", len(c))
print("Depois da juncao:", len(d))
print("Sem segmento:", d.segmento.eq("Sem segmento").sum())
print("Anuais elegiveis:", d.elegivel.sum())

rows = []

def comparar(x, recorte, plano, segmento, janela):
    ctrl = x[x.grupo.eq("controle")].churn
    if ctrl.empty:
        return

    for grupo in ["conteudo", "desafio", "cupom"]:
        trat = x[x.grupo.eq(grupo)].churn
        if trat.empty:
            continue

        n0, n1 = len(ctrl), len(trat)
        k0, k1 = int(ctrl.sum()), int(trat.sum())
        p0, p1 = k0/n0, k1/n1
        u = p0-p1

        se = np.sqrt(
            p0*(1-p0)/n0 + p1*(1-p1)/n1
        )

        _, pv = fisher_exact(
            [[k0, n0-k0], [k1, n1-k1]]
        )

        rows.append(dict(
            janela=janela, recorte=recorte,
            plano=plano, segmento=segmento,
            grupo=grupo, n_controle=n0,
            n_tratamento=n1, saidas_controle=k0,
            saidas_tratamento=k1,
            churn_controle=p0, churn_tratamento=p1,
            uplift=u, erro_padrao=se,
            ic95_inf=u-1.96*se,
            ic95_sup=u+1.96*se,
            p_valor=pv,
            retidos_incrementais=u*n1,
            amostra_pequena=min(n0,n1)<50
        ))

for inicio in [INICIO, INICIO+pd.Timedelta(days=1)]:
    janela = inicio.strftime("%Y-%m-%d")
    d["churn"] = d.fim.between(inicio, FIM)

    comparar(d, "geral", "todos", "todos", janela)

    for plano, x in d.groupby("plano"):
        comparar(x, "plano", plano, "todos", janela)

    for seg, x in d.groupby("segmento"):
        comparar(x, "segmento", "todos", seg, janela)

    for (plano, seg), x in d.groupby(["plano", "segmento"]):
        comparar(x, "plano_segmento", plano, seg, janela)

    anuais = d[d.elegivel]

    comparar(
        anuais, "anual_elegivel",
        "anual", "todos", janela
    )

    for seg, x in anuais.groupby("segmento"):
        comparar(
            x, "anual_elegivel_segmento",
            "anual", seg, janela
        )

r = pd.DataFrame(rows)

# Familia principal: seis comparacoes plano x intervencao.
# Definida apos a revisao dos resultados.
principal = r.recorte.eq("plano")
r["familia"] = np.where(principal, "principal", "exploratoria")

# A segunda janela e uma analise de sensibilidade.
r["sensibilidade"] = r.janela.ne("2026-08-10")

m = 6
n_exp = int((~principal & ~r.sensibilidade).sum())
fatores = np.where(principal, m, n_exp)

r["p_bonferroni"] = (r.p_valor*fatores).clip(upper=1)
r["significativo"] = r.p_bonferroni.lt(0.05)

z = norm.ppf(1-0.05/(2*fatores))
r["ic_bonf_inf"] = r.uplift-z*r.erro_padrao
r["ic_bonf_sup"] = r.uplift+z*r.erro_padrao

SAIDA.mkdir(parents=True, exist_ok=True)
r.to_csv(SAIDA / "efeitos_segmentados.csv", index=False)

print("\nComparacoes:", m)
print("\nResultados significativos apos Bonferroni:")
print(r.loc[r.significativo, [
    "janela", "recorte", "plano", "segmento",
    "grupo", "uplift", "p_bonferroni"
]].to_string(index=False))

print("\nResultados dos anuais elegiveis:")
print(r.loc[r.recorte.eq("anual_elegivel"), [
    "janela", "grupo", "uplift",
    "ic95_inf", "ic95_sup", "p_bonferroni"
]].round(4).to_string(index=False))
