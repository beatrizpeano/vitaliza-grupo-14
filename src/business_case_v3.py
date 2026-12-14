"""Sensibilidade isolada de reversao e premissas financeiras."""

import csv
from src.business_case_v2 import ROOT, load_inputs, simulate

def cenarios_reversao():
    cenarios, ltv = load_inputs()
    base = cenarios["base"]
    resultados = []

    for nome, origem in [
        ("conservador", "conservador"),
        ("base", "base"),
        ("otimista", "otimista")
    ]:
        taxa = float(cenarios[origem]["efeito_desafio"])
        if nome == "otimista":
            taxa = 2 * float(base["efeito_desafio"]) - float(
                cenarios["conservador"]["efeito_desafio"]
            )
        tratados = float(base["desafios"])
        entrada = dict(base)
        entrada["retidos_estimados"] = str(taxa * tratados)

        resultado, fluxo = simulate(
            entrada, ltv,
            initial=15000,
            fixed=1000,
            months=12,
            transfer=.75,
            refresh=.25
        )

        resultados.append(dict(
            cenario=nome,
            taxa_reversao_incremental=taxa,
            **resultado
        ))

    return resultados

def main():
    resultados = cenarios_reversao()
    destino = ROOT / "saidas/business_case/reversao_isolada.csv"

    with destino.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=resultados[0].keys()
        )
        writer.writeheader()
        writer.writerows(resultados)

    for resultado in resultados:
        print(resultado)

if __name__ == "__main__":
    main()
