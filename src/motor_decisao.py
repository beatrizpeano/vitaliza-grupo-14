"""Motor de decisão de retenção da Vitaliza."""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import milp, Bounds, LinearConstraint

ROOT = Path(__file__).resolve().parents[1]

ORCAMENTO = 40000.0
CUSTO_EMAIL = 0.01
CUSTO_CUPOM = 35.91


def decidir(
    clientes,
    efeitos,
    ltv,
    resgate=0.25,
    custo_ia=0.05,
    custo_operacional=0.0,
    orcamento=ORCAMENTO,
    conservador=True,
    threshold=0.0,
):
    """Seleciona intervenções sob restrição de orçamento."""

    clientes = clientes.copy()

    assert clientes.user_id.is_unique
    assert clientes.score_churn.between(0, 1).all()
    assert 0 <= resgate <= 1
    assert 0 <= threshold <= 1
    assert min(custo_ia, custo_operacional, orcamento) >= 0

    clientes["acao"] = "nao_contatar"
    clientes["canal"] = "nenhum"
    clientes["custo_esperado"] = 0.0
    clientes["custo_reservado"] = 0.0
    clientes["uplift_referencia"] = 0.0
    clientes["valor_incremental"] = 0.0
    clientes["motivo"] = "Sem evidencia suficiente"

    elegiveis = clientes[
        clientes.plano.eq("mensal")
        & clientes.score_churn.ge(threshold)
    ].sort_values("score_churn", ascending=False)

    efeitos = efeitos[
        efeitos.janela.eq("2026-08-10")
        & efeitos.recorte.eq("plano")
        & efeitos.plano.eq("mensal")
        & efeitos.significativo.eq(True)
    ]

    acoes = []

    for e in efeitos.itertuples():

        if e.grupo not in ["desafio", "cupom"]:
            continue

        desconto = CUSTO_CUPOM if e.grupo == "cupom" else 0

        contato = CUSTO_EMAIL + custo_ia + custo_operacional
        custo = contato + desconto * resgate

        # Reserva integral protege o teto orçamentário.
        reserva = contato + desconto

        uplift = e.ic_bonf_inf if conservador else e.uplift
        valor = uplift * ltv - custo

        if valor > 0:
            acoes.append({
                "acao": e.grupo,
                "custo": custo,
                "reserva": reserva,
                "uplift": uplift,
                "valor": valor,
            })

    if not acoes or elegiveis.empty:
        return clientes

    a = pd.DataFrame(acoes)

    # Otimização inteira das quantidades por intervenção.
    restricoes = LinearConstraint(
        np.vstack([
            np.ones(len(a)),
            a.reserva.to_numpy(),
        ]),
        lb=[0, 0],
        ub=[len(elegiveis), orcamento],
    )

    sol = milp(
        c=-a.valor.to_numpy(),
        integrality=np.ones(len(a)),
        bounds=Bounds(0, len(elegiveis)),
        constraints=restricoes,
    )

    if not sol.success:
        raise RuntimeError(sol.message)

    a["quantidade"] = np.rint(sol.x).astype(int)
    a = a.sort_values("valor", ascending=False)

    inicio = 0

    for acao in a.itertuples():
        fim = inicio + acao.quantidade
        idx = elegiveis.iloc[inicio:fim].index

        clientes.loc[idx, "acao"] = acao.acao
        clientes.loc[idx, "canal"] = "email"
        clientes.loc[idx, "custo_esperado"] = acao.custo
        clientes.loc[idx, "custo_reservado"] = acao.reserva
        clientes.loc[idx, "uplift_referencia"] = acao.uplift
        clientes.loc[idx, "valor_incremental"] = acao.valor
        clientes.loc[idx, "motivo"] = (
            "Evidencia por plano e valor incremental positivo"
        )

        inicio = fim

    assert clientes.custo_reservado.sum() <= orcamento + 0.001

    return clientes


def resumir(resultado):
    """Consolida custos e resultados estimados."""

    return resultado.groupby(
        ["plano", "acao", "canal"]
    ).agg(
        clientes=("user_id", "count"),
        custo_esperado=("custo_esperado", "sum"),
        custo_reservado=("custo_reservado", "sum"),
        retidos_estimados=("uplift_referencia", "sum"),
        valor_incremental=("valor_incremental", "sum"),
    ).reset_index()
