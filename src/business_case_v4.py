"""Piloto causal de retenção e projeção financeira revisada."""

import csv
import math
from pathlib import Path

import pandas as pd

from src.motor_decisao import (
    alocar, ler_politica, premissas, resumir
)
from src.business_case_v2 import load_inputs, simulate

RAIZ = Path(__file__).resolve().parents[1]


def tamanho_amostra(p0, efeito):
    """Aproximação normal: alfa 5%, poder 80%."""
    p1 = p0 - efeito
    media = (p0 + p1) / 2
    return math.ceil((
        (
            1.959964 * math.sqrt(2 * media * (1-media))
            + .841621 * math.sqrt(
                p0*(1-p0) + p1*(1-p1)
            )
        ) / efeito
    ) ** 2)


def churn_equivalente(retidos, base=14753, churn=.066):
    """Simulação de taxa mensal equivalente em 60 dias."""
    return 1 - math.sqrt(
        (1-churn)**2 + retidos/base
    )


def main():
    lote = pd.read_parquet(
        RAIZ / "dados/processados/"
        "scores_corte_2026-09-30.parquet"
    )
    politica = ler_politica()
    _, ltv = load_inputs()

    assert len(lote) == 14753
    assert lote.user_id.is_unique

    elegiveis = int(lote.elegivel_acao.sum())

    p = premissas(politica, "central", .25)

    decisao = alocar(
        lote, p,
        frac_controle=1600/elegiveis,
        teto={"whatsapp": 0, "cs": 0},
        semente=42
    )

    resumo = resumir(decisao, p)

    assert resumo["controle_mensal"] >= 1552
    assert resumo["desafios"] >= 1552
    assert resumo["cupons"] == 0
    assert resumo["reserva"] <= 40000

    controles = decisao.grupo.isin(
        ["controle", "controle_anual"]
    )
    assert decisao.loc[
        controles, "acao"
    ].eq("nao_contatar").all()

    resultados = []
    fluxos = []

    for nome, efeito in [
        ("conservador", .0126),
        ("base", .0405),
        ("otimista", .0684)
    ]:
        linha = dict(resumo)
        linha["retidos_estimados"] = (
            resumo["desafios"] * efeito
        )

        # Exclui os controles da população operacional
        # usada na projeção de ondas futuras.
        linha["elegiveis_acao"] = resumo["desafios"]

        for meses in (6, 12, 24, 36):
            resultado, fluxo = simulate(
                linha, ltv,
                initial=15000,
                fixed=1000,
                months=meses,
                transfer=.75,
                refresh=.25
            )

            resultados.append({
                "cenario": nome,
                "uplift": efeito,
                "controle": resumo["controle_mensal"],
                "tratamento": resumo["desafios"],
                "retidos_primeira_onda":
                    linha["retidos_estimados"]*.75,
                "churn_equivalente": churn_equivalente(
                    linha["retidos_estimados"]*.75
                ),
                **resultado
            })

            if meses == 36:
                fluxos.extend(
                    {"cenario": nome, **r}
                    for r in fluxo
                )

    saida = RAIZ / "saidas/business_case"
    saida.mkdir(parents=True, exist_ok=True)

    pd.DataFrame(resultados).to_csv(
        saida / "cenarios_v4.csv", index=False
    )
    pd.DataFrame(fluxos).to_csv(
        saida / "fluxo_mensal_v4.csv", index=False
    )
    pd.DataFrame([resumo]).to_csv(
        saida / "piloto_v4.csv", index=False
    )


    # Exportação operacional da política V4.
    decisao.to_parquet(
        RAIZ / "dados/processados/"
        "decisao_v4_corte_2026-09-30.parquet",
        index=False
    )

    assert len(decisao) == 14753
    assert decisao.user_id.is_unique

    decisao.groupby(
        ["segmento", "grupo", "acao"]
    ).size().rename("assinantes").reset_index().to_csv(
        saida / "segmentos_v4.csv", index=False
    )

    decisao.groupby(
        ["grupo", "plano", "acao", "canal"]
    ).agg(
        assinantes=("user_id", "size"),
        custo=("custo_esperado", "sum"),
        reserva=("reserva", "sum")
    ).reset_index().to_csv(
        saida / "alocacao_v4.csv", index=False
    )

    print("Amostra mínima por braço:",
          tamanho_amostra(.1167988464, .0405*.75))
    print("Alocação:", resumo)

    tabela = pd.DataFrame(resultados)
    print(tabela[tabela.meses.eq(12)].to_string(index=False))


if __name__ == "__main__":
    main()
