"""Simulação financeira do motor de retenção."""

from itertools import product
from pathlib import Path

import pandas as pd

from motor_decisao import decidir

ROOT = Path(__file__).resolve().parents[1]


def simular(clientes, efeitos, ltv):
    linhas = []

    cenarios = {
        "conservador": (True, 0.5),
        "base": (False, 1.0),
        "otimista": (False, 1.5),
    }

    for (nome, (conservador, fator)), resgate, custo_ia in product(
        cenarios.items(),
        [0.10, 0.25, 0.50, 1.00],
        [0.05, 0.10, 0.20],
    ):
        r = decidir(
            clientes,
            efeitos,
            ltv * fator,
            resgate=resgate,
            custo_ia=custo_ia,
            conservador=conservador,
        )

        linhas.append({
            "cenario": nome,
            "fator_ltv": fator,
            "taxa_resgate": resgate,
            "custo_ia_unitario": custo_ia,
            "clientes": len(r),
            "contatados": int(r.acao.ne("nao_contatar").sum()),
            "desafios": int(r.acao.eq("desafio").sum()),
            "cupons": int(r.acao.eq("cupom").sum()),
            "nao_contatados": int(r.acao.eq("nao_contatar").sum()),
            "retidos_incrementais_estimados": r.uplift_referencia.sum(),
            "custo_esperado": r.custo_esperado.sum(),
            "orcamento_reservado": r.custo_reservado.sum(),
            "valor_incremental_liquido": r.valor_incremental.sum(),
            "saldo_orcamentario": 40000-r.custo_reservado.sum(),
        })

    return pd.DataFrame(linhas)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--scores", required=True)
    args = parser.parse_args()

    clientes = pd.read_csv(args.scores)

    efeitos = pd.read_csv(
        ROOT / "saidas/uplift/efeitos_segmentados.csv"
    )

    ltv = pd.read_csv(
        ROOT / "saidas/uplift/ltv_por_plano.csv"
    ).set_index("plano").loc["mensal", "ltv_margem"]

    resultado = simular(clientes, efeitos, ltv)

    saida = ROOT / "saidas/motor"
    saida.mkdir(parents=True, exist_ok=True)

    resultado.to_csv(saida / "cenarios.csv", index=False)

    print(resultado.round(2).to_string(index=False))
    print("\nCenarios gerados:", len(resultado))
