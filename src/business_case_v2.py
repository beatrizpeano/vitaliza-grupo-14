import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def load_inputs():
    with (ROOT / "saidas/decisao/cenarios.csv").open() as f:
        scenarios = {
            r["cenario"]: r for r in csv.DictReader(f)
        }
    with (ROOT / "saidas/uplift/ltv_por_plano.csv").open() as f:
        ltv = next(r for r in csv.DictReader(f)
                   if r["plano"] == "mensal")
    return scenarios, ltv

def simulate(row, ltv, initial, fixed, months=12,
             transfer=.75, refresh=.25, pilot_once=True):

    margin = float(ltv["margem"])
    churn = float(ltv["churn"])
    retained = float(row["retidos_estimados"])
    eligible = float(row["elegiveis_acao"])
    treated = float(row["desafios"]) + float(row["cupons"])
    pilot = float(row["custo_piloto_canal"])
    recurring = float(row["custo_esperado"]) - pilot
    reserve = float(row["reserva"]) - pilot

    if not (0 <= transfer <= 1 and 0 <= refresh <= 1
            and 0 <= churn <= 1 and treated > 0
            and initial >= 0 and fixed >= 0
            and reserve >= recurring >= 0
            and months >= 1):
        raise ValueError("Premissas invalidas")

    pool = eligible
    active = benefit = matured = predicted = 0.
    cost = initial
    npv = -initial
    payback = None
    arrivals = {}
    flows = []

    for m in range(1, months + 1):
        new = arrivals.pop(m, 0.)
        matured += new
        active = active * (1 - churn) + new
        spend = reserved = contacts = 0.

        if m >= 4 and m % 2 == 0:
            if m > 4:
                pool += eligible * refresh

            contacts = min(pool, treated)
            fraction = contacts / treated
            pool -= contacts

            extra = pilot if m == 4 else (
                0 if pilot_once else pilot * fraction
            )

            spend = recurring * fraction + extra
            reserved = reserve * fraction + extra

            if reserved > 40000.01:
                raise ValueError("Reserva CRM excedida")

            expected = retained * transfer * fraction
            arrivals[m + 2] = expected
            predicted += expected

        monthly_margin = active * margin
        monthly_cost = fixed + spend
        benefit += monthly_margin
        cost += monthly_cost
        net = benefit - cost
        npv += (monthly_margin - monthly_cost) / 1.15**(m/12)

        if net >= 0 and payback is None:
            payback = m

        flows.append(dict(
            mes=m, contatos_mensais=contacts,
            retidos_maturados=matured,
            retidos_previstos=predicted,
            margem=monthly_margin,
            custo=monthly_cost,
            reserva_crm=reserved,
            resultado_acumulado=net
        ))

    return dict(
        meses=months, investimento_inicial=initial,
        custo_fixo_mensal=fixed,
        margem=benefit, custo=cost,
        resultado=benefit-cost,
        roi=(benefit-cost)/cost if cost else None,
        vpl=npv, payback=payback,
        retidos_previstos=predicted,
        retidos_maturados=matured,
        custo_fixo_maximo=(benefit-cost+fixed*months)/months
    ), flows

def main():
    scenarios, ltv = load_inputs()
    results, flows = [], []

    for name, row in scenarios.items():
        transfer = {
            "conservador": .5,
            "base": .75,
            "otimista": 1.
        }[name]

        for strategy, initial, fixed in [
            ("integral", 330000, 38000),
            ("enxuta", 15000, 1000)
        ]:
            for months in (6, 12, 24, 36):
                result, detail = simulate(
                    row, ltv, initial, fixed,
                    months, transfer
                )
                results.append(dict(
                    estrategia=strategy,
                    cenario=name, **result
                ))
                if months == 36:
                    flows.extend(dict(
                        estrategia=strategy,
                        cenario=name, **r
                    ) for r in detail)

    out = ROOT / "saidas/business_case"
    out.mkdir(parents=True, exist_ok=True)

    for filename, data in [
        ("cenarios_v2.csv", results),
        ("fluxo_mensal_v2.csv", flows)
    ]:
        with (out / filename).open("w", newline="") as f:
            writer = csv.DictWriter(
                f, fieldnames=data[0].keys()
            )
            writer.writeheader()
            writer.writerows(data)

    for r in results:
        if r["meses"] == 12:
            print(r)

if __name__ == "__main__":
    main()
