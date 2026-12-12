"""Sensibilidade financeira das intervencoes."""
from pathlib import Path
import pandas as pd
from receita import receita_no_corte

ROOT = Path(__file__).resolve().parents[1]
B = ROOT / "dados/brutos"
P = ROOT / "dados/processados"
S = ROOT / "saidas/uplift"

CUSTO_MENSAL = 4.20

p = pd.read_parquet(P / "assinaturas_periodos.parquet")
e = pd.read_csv(B / "eventos_assinatura.csv")
pg = pd.read_csv(B / "pagamentos.csv", dtype={"valor": str})

r, _ = receita_no_corte(p, e, pg, "2026-08-09")

ltv = r.groupby("plano").receita_liq_mes.mean().to_frame("arpu")

s = pd.read_parquet(P / "serie_mensal.parquet")
s = s[
    s.recorte.eq("plano")
    & s.mes.astype(str).between("2026-04", "2026-07")
]
h = s.groupby("grupo")[["perdas", "ativos_inicio"]].sum()

ltv["churn"] = h.perdas / h.ativos_inicio
ltv["margem"] = ltv.arpu - CUSTO_MENSAL
ltv["ltv_margem"] = ltv.margem / ltv.churn

u = pd.read_csv(S / "efeitos_segmentados.csv")
u = u[
    u.janela.eq("2026-08-10")
    & u.recorte.eq("plano")
    & u.plano.eq("mensal")
]

rows = []

for a in u.itertuples():
    for fator in [0.5, 1.0, 1.5]:
        valor = ltv.loc[a.plano, "ltv_margem"] * fator

        taxas = [0.1, 0.25, 0.5, 1.0] if a.grupo == "cupom" else [0.0]

        for resgate in taxas:
            beneficio = 35.91 if a.plano == "mensal" else 25.0
            custo = 0.01 + beneficio * resgate
            ganho = a.uplift * valor
            rows.append(dict(
                plano=a.plano,
                grupo=a.grupo,
                fator_ltv=fator,
                ltv=valor,
                taxa_resgate=resgate,
                uplift=a.uplift,
                significativo=a.significativo,
                custo_por_cliente=custo,
                resultado_por_1000=1000*(ganho-custo),
                resultado_conservador=1000*(
                    a.ic_bonf_inf*valor-custo
                )
            ))

f = pd.DataFrame(rows)

ltv.to_csv(S / "ltv_por_plano.csv")
f.to_csv(S / "sensibilidade_financeira.csv", index=False)

print("\nLTV POR PLANO")
print(ltv.round(4).to_string())

print("\nAnual: inconclusivo; sem projecao financeira.")
print("\nCENARIO BASE")
print(f[f.fator_ltv.eq(1)].round(4).to_string(index=False))
