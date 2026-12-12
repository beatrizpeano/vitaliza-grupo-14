"""Segmentacao anterior a campanha de agosto."""
from pathlib import Path
import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from features import montar_features

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "dados/processados"
P.mkdir(parents=True, exist_ok=True)

df = montar_features("2026-08-09")
# Exclui agregado mensal para evitar uso de dados
# posteriores ao corte intramensal de 09/08.
# Os segmentos nao sao diretamente equivalentes aos
# do notebook 03, que utiliza cinco variaveis.
df = df.drop(columns=["sessoes_app_mes"])

assert df.index.is_unique

df.to_parquet(
    P / "features_corte_2026-08-09.parquet"
)

novos = df.tempo_casa_meses < 3
base = df.loc[~novos]

cols = [
    "treinos_semana",
    "dias_sem_treinar",
    "ritmo_recente",
    "pct_ar_livre"
]

X = base[cols].copy()

for col in cols[:3]:
    X[col] = np.log1p(X[col]).fillna(0)

X["pct_ar_livre"] = X["pct_ar_livre"].fillna(
    X["pct_ar_livre"].median()
)

assert np.isfinite(X.to_numpy()).all()

scaler = StandardScaler()
Z = scaler.fit_transform(X)

assert np.isfinite(Z).all()

km = KMeans(
    n_clusters=4,
    n_init=10,
    random_state=0
).fit(Z)

assert np.isfinite(km.cluster_centers_).all()
assert np.isfinite(km.inertia_)

centros = pd.DataFrame(
    scaler.inverse_transform(km.cluster_centers_),
    columns=cols
)

nomes = {}
nomes[centros.dias_sem_treinar.idxmax()] = "Adormecidos"

resto = centros.drop(index=list(nomes))
nomes[resto.treinos_semana.idxmin()] = "Esporádicos"

resto = centros.drop(index=list(nomes))
nomes[resto.pct_ar_livre.idxmax()] = "Ao ar livre"
nomes[resto.pct_ar_livre.idxmin()] = "Em casa"

df["segmento"] = "Recém-chegados"
df.loc[base.index, "segmento"] = pd.Series(
    km.labels_, index=base.index
).map(nomes)

assert df.segmento.notna().all()
assert df.segmento.nunique() == 5

df[["segmento"]].to_parquet(
    P / "segmentos_corte_2026-08-09.parquet"
)

print(df.segmento.value_counts())
print("Total:", len(df))
print("Segmentacao historica concluida.")
