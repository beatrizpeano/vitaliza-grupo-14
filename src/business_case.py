"""Business case integrado ao motor oficial de retenção."""

import math
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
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

def churn_equivalente(retidos, base=14753, churn=.066):
    """Simulação de taxa mensal equivalente em 60 dias."""
    return 1 - math.sqrt(
        (1-churn)**2 + retidos/base
    )


def gerar_planilha():
    R = Path(__file__).resolve().parents[1]
    dados = pd.read_csv(
        R / "saidas/business_case/cenarios.csv"
    )
    piloto = pd.read_csv(
        R / "saidas/business_case/piloto.csv"
    ).iloc[0]
    ltv = pd.read_csv(
        R / "saidas/uplift/ltv_por_plano.csv"
    ).set_index("plano").loc["mensal"]

    wb = Workbook()
    res = wb.active
    res.title = "Resumo"
    p = wb.create_sheet("Premissas")

    premissas = [
        ("Premissa", "Valor", "Fonte"),
        ("Base", 14753, "Enunciado"),
        ("Tratados mensais", int(piloto.desafios), "Motor oficial"),
        ("Controle mensal", int(piloto.controle_mensal), "Motor oficial"),
        ("Custo por onda completa", float(piloto.custo_esperado), "Motor oficial"),
        ("Margem mensal", float(ltv.margem), "LTV por plano"),
        ("Churn mensal do plano", float(ltv.churn), "LTV por plano"),
        ("Transferência", .75, "Hipótese"),
        ("Reposição por onda", .25, "Hipótese"),
        ("Investimento inicial", 15000, "Hipótese"),
        ("Custo fixo mensal", 1000, "Hipótese"),
        ("Desconto anual", .15, "Hipótese"),
        ("Churn global", .066, "Enunciado"),
        ("Uplift conservador", float(dados.loc[dados.cenario.eq("conservador"), "uplift"].iloc[0]), "Motor oficial"),
        ("Uplift base", float(dados.loc[dados.cenario.eq("base"), "uplift"].iloc[0]), "Motor oficial"),
        ("Uplift otimista", .0684, "Sensibilidade")
    ]
    for linha in premissas:
        p.append(linha)

    res.append([
        "Cenário", "Prazo", "Margem", "Custo",
        "Resultado", "ROI", "VPL", "Payback"
    ])

    for nome, ref in [
        ("Conservador", 14),
        ("Base", 15),
        ("Otimista", 16)
    ]:
        s = wb.create_sheet(nome)
        s.append([
            "Mês", "Elegíveis", "Contatos",
            "Saldo", "Retidos previstos",
            "Novos maturados", "Retidos ativos",
            "Margem", "Custo", "Resultado acumulado",
            "Fluxo descontado", "Payback auxiliar"
        ])

        s.append([
            0, 0, 0, "=Premissas!B3",
            0, 0, 0, 0, "=Premissas!B10",
            "=-I2", "=-I2", 999
        ])

        for mes in range(1, 37):
            r = mes + 2
            a = r - 1
            maturados = f"=E{r-2}" if mes >= 2 else "=0"

            s.append([
                mes,
                f"=D{a}+IF(AND(A{r}>4,MOD(A{r},2)=0),Premissas!B3*Premissas!B9,0)",
                f"=IF(AND(A{r}>=4,MOD(A{r},2)=0),MIN(B{r},Premissas!B3),0)",
                f"=B{r}-C{r}",
                f"=C{r}*Premissas!B{ref}*Premissas!B8",
                maturados,
                f"=G{a}*(1-Premissas!B7)+F{r}",
                f"=G{r}*Premissas!B6",
                f"=Premissas!B11+C{r}/Premissas!B3*Premissas!B5",
                f"=J{a}+H{r}-I{r}",
                f"=(H{r}-I{r})/(1+Premissas!B12)^(A{r}/12)",
                f"=IF(J{r}>=0,A{r},999)"
            ])

        for prazo in (6, 12, 24, 36):
            fim = prazo + 2
            r = res.max_row + 1
            res.append([
                nome, prazo,
                f"=SUM('{nome}'!H2:H{fim})",
                f"=SUM('{nome}'!I2:I{fim})",
                f"=C{r}-D{r}",
                f"=E{r}/D{r}",
                f"=SUM('{nome}'!K2:K{fim})",
                f'=IF(MIN(\'{nome}\'!L2:L{fim})=999,"Não atingido",MIN(\'{nome}\'!L2:L{fim}))'
            ])
            res.cell(r, 6).number_format = "0.0%"

    for s in wb:
        s.freeze_panes = "B2"
        for c in s[1]:
            c.fill = PatternFill("solid", fgColor="17365D")
            c.font = Font(color="FFFFFF", bold=True)
        for col in s.columns:
            largura = max(len(str(col[0].value)) + 3, 19)
            s.column_dimensions[
                get_column_letter(col[0].column)
            ].width = largura

    for r in (7, 8, 9, 12, 13, 14, 15, 16):
        p.cell(r, 2).number_format = "0.00%"

    for r in range(2, res.max_row + 1):
        for c in (3, 4, 5, 7):
            res.cell(r, c).number_format = '#,##0.00'

    wb.save(R / "docs/Vitaliza_ROI.xlsx")


def main():
    cenarios, ltv = load_inputs()
    base = cenarios["base"]
    tratados = int(base["desafios"])

    assert tratados > 0
    assert int(base["controle_mensal"]) > 0
    assert tratados + int(base["controle_mensal"]) == int(base["elegiveis_acao"])
    assert int(base["cupons"]) == 0
    assert float(base["reserva"]) <= 40000

    resultados, fluxos = [], []

    for nome, efeito in [
        ("conservador", float(cenarios["conservador"]["efeito_desafio"])),
        ("base", float(base["efeito_desafio"])),
        ("otimista", .0684)
    ]:
        linha = dict(base)
        linha["retidos_estimados"] = tratados * efeito
        linha["elegiveis_acao"] = tratados

        for meses in (6, 12, 24, 36):
            resultado, fluxo = simulate(
                linha, ltv, initial=15000,
                fixed=1000, months=meses,
                transfer=.75, refresh=.25
            )

            resultados.append(dict(
                cenario=nome, uplift=efeito,
                controle=int(base["controle_mensal"]),
                tratamento=tratados,
                retidos_primeira_onda=tratados*efeito*.75,
                churn_equivalente=churn_equivalente(
                    tratados*efeito*.75
                ),
                **resultado
            ))

            if meses == 36:
                fluxos.extend(
                    dict(cenario=nome, **r)
                    for r in fluxo
                )

    saida = ROOT / "saidas/business_case"

    pd.DataFrame(resultados).to_csv(
        saida / "cenarios.csv", index=False
    )
    pd.DataFrame(fluxos).to_csv(
        saida / "fluxo_mensal.csv", index=False
    )
    pd.DataFrame([base]).to_csv(
        saida / "piloto.csv", index=False
    )

    gerar_planilha()

    tabela = pd.DataFrame(resultados)
    print(tabela[tabela.meses.eq(12)].to_string(index=False))

if __name__ == "__main__":
    main()
