"""Compara, conta a conta, os dois cálculos de receita mensal equivalente em 30/09/2026.

Método do PR #2 (src/receita.py) x conferência independente (src/receita_conferencia.py).
Grava só números agregados em saidas/financeiro/comparacao_metodos.json (nenhum user_id).
Uso, na raiz do repositório, depois do notebook 01: python src/comparar_receitas.py
"""
import json
from pathlib import Path

import pandas as pd

from receita import receita_no_corte
from receita_conferencia import calcular_receita

RAIZ = Path(__file__).resolve().parents[1]
CORTE = pd.Timestamp("2026-09-30")


def main():
    periodos = pd.read_parquet(RAIZ / "dados/processados/assinaturas_periodos.parquet")
    eventos = pd.read_csv(RAIZ / "dados/brutos/eventos_assinatura.csv")
    pagamentos = pd.read_csv(RAIZ / "dados/brutos/pagamentos.csv", dtype={"valor": str})

    vitor, _ = receita_no_corte(periodos, eventos, pagamentos, CORTE)
    ativos = periodos[(periodos.inicio_pago <= CORTE) & (periodos.fim.isna() | (periodos.fim > CORTE))].set_index("user_id")
    conf, _ = calcular_receita(ativos, pagamentos)

    d = pd.DataFrame({"plano": ativos["plano"],
                      "pr2": vitor["receita_liq_mes"].reindex(ativos.index),
                      "conferencia": conf["equivalente_liq_mes"].reindex(ativos.index)})
    comuns = d.pr2.notna() & d.conferencia.notna()
    so_pr2 = d.pr2.notna() & d.conferencia.isna()
    c = conf.loc[so_pr2[so_pr2].index]
    fora = c[c.valor.notna() & ~c.ciclo_vigente]

    # o que aconteceu com as contas "fora do ciclo" depois do último pagamento aprovado
    pg = pagamentos[pagamentos.user_id.isin(fora.index)].copy()
    utc = pg.data_hora.str.endswith("Z")
    pg["t"] = pd.to_datetime(pg.data_hora.str.rstrip("Z").str.replace("T", " ", regex=False))
    pg.loc[utc, "t"] -= pd.Timedelta(hours=3)
    pg = pg.join(fora["t"].rename("t_ultimo"), on="user_id")
    depois = pg[(pg.t > pg.t_ultimo) & (pg.t < CORTE + pd.Timedelta(days=1))]
    ev = eventos[eventos.user_id.isin(fora.index) & (eventos.data_hora.str[:7] == "2026-09")]
    fim_ciclo = fora.apply(lambda r: r.t + pd.DateOffset(months=1 if r.plano == "mensal" else 12), axis=1)

    r = {
        "pr2": {"contas": int(d.pr2.notna().sum()), "receita_liq_mes": round(float(d.pr2.sum()), 2)},
        "conferencia": {"contas": int(d.conferencia.notna().sum()), "receita_liq_mes": round(float(d.conferencia.sum()), 2)},
        "contas_comuns": {"contas": int(comuns.sum()), "pr2": round(float(d.pr2[comuns].sum()), 2),
                          "conferencia": round(float(d.conferencia[comuns].sum()), 2),
                          "contas_com_diferenca_acima_de_1_centavo": int(((d.pr2 - d.conferencia)[comuns].abs() > 0.01).sum())},
        "so_no_pr2": {"contas": int(so_pr2.sum()), "receita_liq_mes": round(float(d.pr2[so_pr2].sum()), 2),
                      "por_plano": {k: int(v) for k, v in d[so_pr2].plano.value_counts().items()},
                      "fora_do_ciclo": int(len(fora)), "estorno_pendente": int(c.reversao_pendente.sum()),
                      "fora_do_ciclo_com_cobranca_recusada_depois": int(depois[depois.status == "recusado"].user_id.nunique()),
                      "fora_do_ciclo_com_periodo_carencia_em_setembro": int(ev[ev.evento == "periodo_carencia"].user_id.nunique()),
                      "fim_do_ciclo_entre": [str(fim_ciclo.min().date()), str(fim_ciclo.max().date())]},
    }
    saida = RAIZ / "saidas/financeiro"
    saida.mkdir(parents=True, exist_ok=True)
    (saida / "comparacao_metodos.json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(r, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
