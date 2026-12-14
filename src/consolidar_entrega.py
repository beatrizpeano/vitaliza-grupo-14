"""Consolidação financeira da V4."""
from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

R = Path(__file__).resolve().parents[1]
dados = pd.read_csv(
    R / "saidas/business_case/cenarios_v4.csv"
)
piloto = pd.read_csv(
    R / "saidas/business_case/piloto_v4.csv"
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
    ("Tratados mensais", int(piloto.desafios), "V4"),
    ("Controle mensal", int(piloto.controle_mensal), "V4"),
    ("Custo por onda completa", float(piloto.custo_esperado), "V4"),
    ("Margem mensal", float(ltv.margem), "LTV por plano"),
    ("Churn mensal do plano", float(ltv.churn), "LTV por plano"),
    ("Transferência", .75, "Hipótese"),
    ("Reposição por onda", .25, "Hipótese"),
    ("Investimento inicial", 15000, "Hipótese"),
    ("Custo fixo mensal", 1000, "Hipótese"),
    ("Desconto anual", .15, "Hipótese"),
    ("Churn global", .066, "Enunciado"),
    ("Uplift conservador", .0126, "Limite inferior"),
    ("Uplift base", .0405, "Experimento"),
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

wb.save(R / "docs/Vitaliza_ROI_V4.xlsx")

# Atualização documental sem apagar histórico
doc = R / "docs/business_case_retencao.md"
texto = doc.read_text()
marcador = "## 10. Política revisada — V4"
texto = texto.split(marcador)[0].rstrip()

bloco = [
    marcador,
    "",
    "A V4 é a proposta recomendada para validação.",
    "As versões anteriores são mantidas como histórico.",
    "",
    "- 1.600 controles mensais e 4.507 tratados.",
    "- 274 controles anuais e 274 testes anuais.",
    "- Desafio como ação mensal; nenhum cupom.",
    "- Piloto de canais adiado.",
    "- Reserva inicial de CRM: R$ 286,86.",
    "- Investimento inicial hipotético: R$ 15 mil.",
    "- Custo fixo hipotético: R$ 1 mil/mês.",
    "",
    "| Cenário | Prazo | Resultado | ROI | VPL |",
    "|---|---:|---:|---:|---:|"
]

for _, r in dados.iterrows():
    bloco.append(
        f"| {r.cenario} | {int(r.meses)} meses | "
        f"R$ {r.resultado:,.2f} | {r.roi:.1%} | "
        f"R$ {r.vpl:,.2f} |"
    )

bloco += [
    "",
    "O cenário base tem VPL negativo em 12 meses.",
    "Não autorizar expansão integral sem validação.",
    "O desenho realizado tem braços desiguais.",
    "Reavaliar poder estatístico, custos reais e uplift.",
    "O efeito otimista é hipótese, não evidência.",
    "A V4 ainda não substitui a política do app.",
    "",
    "Fonte: saidas/business_case/cenarios_v4.csv.",
    "Planilha: docs/Vitaliza_ROI_V4.xlsx.",
    "",
    "Reprodução: python -m src.business_case_v4",
]

doc.write_text(texto + "\n\n" + "\n".join(bloco) + "\n")
print("Planilha e documentação V4 geradas.")
