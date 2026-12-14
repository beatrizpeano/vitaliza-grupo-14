from dataclasses import dataclass, replace
from itertools import product
from pathlib import Path
import csv

@dataclass(frozen=True)
class Scenario:
    name: str
    retained: float = 222.807
    campaign_cost: float = 6328.2
    reserve: float = 6328.2
    margin: float = 31.2243
    churn: float = .1266
    transfer: float = .75
    annual_discount: float = .15
    months: int = 36
    start: int = 4
    interval: int = 2
    waves: int = 17
    fixed_initial: float = 330000
    infra: float = 18000
    crm_cap: float = 40000
    contacts: int = 5770
    monthly_contacts: int = 5496
    eligible_pool: int = 6107
    refresh: float = .25
    ia_unit: float = .05
    ia_reference: float = .05
    extra_monthly: float = 20000
    investment_cap: float = 600000
    funding_months: int = 6

def simulate(s):
    if not (0 <= s.churn <= 1 and 0 <= s.transfer <= 1
            and 0 <= s.refresh <= 1 and s.annual_discount >= 0
            and s.interval >= 2 and s.start >= 1
            and s.months >= 1 and s.waves >= 0):
        raise ValueError("Premissas invalidas")
    if (s.monthly_contacts <= 0
        or s.monthly_contacts > s.contacts
        or s.fixed_initial + s.funding_months *
        (s.infra + s.extra_monthly) > s.investment_cap):
        raise ValueError("Capacidade ou verba invalida")
    if min(s.retained, s.campaign_cost, s.reserve,
           s.margin, s.fixed_initial, s.infra,
           s.extra_monthly, s.ia_unit, s.ia_reference,
           s.contacts, s.eligible_pool, s.crm_cap) < 0:
        raise ValueError("Custos ou volumes invalidos")
    if s.retained > s.contacts or s.reserve < s.campaign_cost:
        raise ValueError("Retencao ou reserva invalida")

    cost = s.campaign_cost + s.contacts * (s.ia_unit-s.ia_reference)
    reserve = s.reserve + s.contacts * (s.ia_unit-s.ia_reference)
    if cost < 0 or reserve > s.crm_cap:
        raise ValueError("Orcamento CRM excedido")

    arrivals = {}
    rows = []
    active = pending = 0.
    cumulative = npv = -s.fixed_initial
    pool = float(s.eligible_pool)
    used = 0
    committed = s.fixed_initial
    payback = discounted = None
    rows.append(dict(month=0, new_retained=0, active=0,
        margin=0, cost=s.fixed_initial, net=-s.fixed_initial,
        cumulative=cumulative, npv=npv, contacts=0, reserve=0))

    for m in range(1, s.months+1):
        active = active*(1-s.churn)+pending
        pending = 0.
        wave = (m >= s.start and
                (m-s.start)%s.interval == 0 and used < s.waves)
        n = spend = reserved = new = 0.
        if wave:
            if used:
                pool += s.eligible_pool*s.refresh
            n = min(pool, s.monthly_contacts)
            if m <= s.funding_months and reserve > 0:
                remaining = (s.investment_cap-committed-
                    (s.funding_months-m+1)*(s.infra+s.extra_monthly))
                n = min(n, max(0, remaining)/reserve*s.monthly_contacts)
            pool -= n
            used += 1
            fraction = n/s.monthly_contacts
            new = s.retained*s.transfer*fraction
            spend = cost*fraction
            reserved = reserve*fraction
            arrivals[m+2] = new

        margin = active*s.margin
        total = spend+s.infra+s.extra_monthly
        if m <= s.funding_months:
            committed += s.infra+s.extra_monthly+reserved
        net = margin-total
        cumulative += net
        npv += net/(1+s.annual_discount)**(m/12)
        rows.append(dict(month=m, new_retained=new, active=active,
            margin=margin, cost=total, net=net,
            cumulative=cumulative, npv=npv, contacts=n,
            reserve=reserved))
        pending = arrivals.pop(m+1, 0.)
        if cumulative >= 0 and payback is None:
            payback = m
        if npv >= 0 and discounted is None:
            discounted = m

    costs = sum(r["cost"] for r in rows)
    benefit = sum(r["margin"] for r in rows)
    return rows, dict(scenario=s.name, months=s.months,
        benefit=benefit, cost=costs, net=benefit-costs,
        roi=(benefit-costs)/costs if costs else None,
        npv=npv, payback=payback, discounted_payback=discounted,
        retained=sum(r["new_retained"] for r in rows),
        committed_initial=committed)

def main():
    out = Path("saidas/business_case")
    out.mkdir(parents=True, exist_ok=True)
    base = Scenario("base")
    scenarios = [
        replace(base, name="conservador", retained=69.2796,
                transfer=.5, churn=.18),
        base,
        replace(base, name="otimista", retained=241.25,
                campaign_cost=9692.967, reserve=39975.87,
                transfer=1, churn=.09)]
    summaries, flows, sensitivity = [], [], []

    for s in scenarios:
        for h in (6, 12, 24, 36):
            rows, summary = simulate(replace(s, months=h))
            summaries.append(summary)
            if h == 36:
                flows.extend(dict(scenario=s.name, **r) for r in rows)

    for t, c, r, ia in product(
            (.5,.75,1), (.09,.1266,.18), (0,.25,1), (.05,.1,.2)):
        _, v = simulate(replace(base, name="sensibilidade",
            transfer=t, churn=c, refresh=r, ia_unit=ia))
        sensitivity.append(dict(transfer=t, churn=c,
                                refresh=r, ia_unit=ia, **v))

    for name, data in [("cenarios", summaries),
                       ("fluxo_mensal", flows),
                       ("sensibilidade", sensitivity)]:
        with (out/(name+".csv")).open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=data[0].keys())
            w.writeheader()
            w.writerows(data)
    for x in summaries:
        print(x)

if __name__ == "__main__":
    main()
