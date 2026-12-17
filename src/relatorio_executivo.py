"""Gera o executivo a partir do resumo verificado no notebook 03."""
import json
from pathlib import Path
from matplotlib.textpath import TextPath

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages


RAIZ = Path(__file__).resolve().parents[1]
SAIDAS = RAIZ / "saidas"
COR = "#15283c"
AZUL = "#15528a"
CINZA = "#e9f0f6"


def numero(valor, casas=0):
    return f"{valor:,.{casas}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def pagina(titulo, subtitulo, numero_pagina):
    fig = plt.figure(figsize=(8.27, 11.69), facecolor="white")
    fig.text(.085, .943, "VITALIZA    GRUPO 13", fontsize=10, weight="bold", color=AZUL)
    fig.text(.085, .897, titulo, fontsize=23, weight="bold", color=COR)
    fig.text(.085, .866, subtitulo, fontsize=10.5, color=COR)
    fig.text(.085, .046, "Case Vitaliza  •  Resumo executivo da análise de assinantes", fontsize=8, color=COR)
    fig.text(.915, .046, f"{numero_pagina}/2", ha="right", fontsize=8, color=COR)
    return fig


def texto(fig, y, corpo, tamanho=11):
    largura = fig.get_figwidth() * 72 * .82
    linhas = []
    linha = ""
    for palavra in corpo.split():
        candidata = f"{linha} {palavra}".lstrip()
        if linha and TextPath((0, 0), candidata.replace("$", r"\$"), size=tamanho).get_extents().width > largura:
            linhas.append(linha)
            linha = palavra
        else:
            linha = candidata
    linhas.append(linha)
    fig.text(.085, y, "\n".join(linhas), fontsize=tamanho, color=COR,
             va="top", linespacing=1.48, parse_math=False)


def titulo(fig, y, frase):
    fig.text(.085, y, frase, size=14, weight="bold", color=AZUL, va="top")


def tabela(fig, y, altura, colunas, linhas, larguras):
    eixo = fig.add_axes((.085, y, .83, altura))
    eixo.axis("off")
    t = eixo.table(cellText=linhas, colLabels=colunas, colWidths=larguras,
                   cellLoc="center", bbox=(0, 0, 1, 1))
    t.auto_set_font_size(False)
    t.set_fontsize(9)
    for (linha, coluna), celula in t.get_celld().items():
        celula.set_edgecolor("white")
        celula.set_facecolor(AZUL if linha == 0 else CINZA if linha % 2 else "#f6f8fb")
        if linha == 0:
            celula.set_text_props(color="white", weight="bold")
        else:
            celula.set_text_props(color=COR, ha="left" if coluna == 0 else "right")


def gerar():
    dados = json.loads((SAIDAS / "segmentacao" / "resumo_segmentos.json").read_text(encoding="utf-8"))
    base, grupos, revisao = dados["base"], dados["segmentos"], dados["revisao"]
    ar, casa = grupos["Ao ar livre"], grupos["Em casa"]
    novos, esp, ad = grupos["Recém-chegados"], grupos["Esporádicos"], grupos["Adormecidos"]
    risco = dados["anuais_adormecidos"]["modelo_ajustado_em_junho"]
    janela = revisao["publico_out_dez"]
    prioridade = janela["Esporádicos"]["ja_desligaram"] + janela["Adormecidos"]["ja_desligaram"]
    renovam = janela["Esporádicos"]["renovam_out_dez"] + janela["Adormecidos"]["renovam_out_dez"]
    arquivo = SAIDAS / "relatorio_executivo_vitaliza.pdf"

    with PdfPages(arquivo, metadata={"Title": "Vitaliza | Retrato dos assinantes e prioridades"}) as pdf:
        fig = pagina("Quem usa a Vitaliza", "Retrato dos pagantes ativos em 30 de setembro de 2026", 1)
        regulares = ar["assinantes"] + casa["assinantes"]
        texto(fig, .821, f"Dos {numero(base['ativos'])} assinantes, {numero(regulares)} ({numero(100 * regulares / base['ativos'], 1)}%) estão nos dois perfis de treino regular. O que os separa é a modalidade. Os Recém-chegados formam um grupo de jornada com menos de três meses de assinatura.")
        titulo(fig, .701, "Dois perfis regulares e três jornadas distintas")
        linhas = [[nome, numero(s["assinantes"]), numero(s["treinos/semana (mediana)"], 2),
                   numero(s["dias sem treinar (mediana)"]), numero(s["aberturas do app/mês (mediana)"], 1),
                   numero(s["tempo de casa em meses (mediana)"], 1), numero(s["plano anual (%)"], 1) + "%"]
                  for nome, s in grupos.items()]
        tabela(fig, .433, .224, ["Perfil", "Pessoas", "Treinos/\nsemana", "Dias sem\ntreinar",
                                  "Aberturas/\nmês", "Casa\n(meses)", "Plano\nanual"],
               linhas, [.23, .12, .13, .13, .13, .13, .13])
        texto(fig, .411, "Treino, recência, aberturas e tempo de casa são medianas. Treinos na janela consideram dias pagos. As aberturas podem incluir os dias de teste no mês de entrada.", tamanho=9.4)
        titulo(fig, .328, "A modalidade diferencia a rotina dos engajados")
        texto(fig, .293, f"Ao ar livre realiza {numero(ar['% treinos ao ar livre (média)'], 0)}% dos treinos fora de casa. Em casa concentra {numero(100 - casa['% treinos ao ar livre (média)'], 0)}% em outras modalidades. Esporádicos treinam pouco e ainda usam o app. Adormecidos estão há {numero(ad['dias sem treinar (mediana)'])} dias sem treinar na mediana.")
        texto(fig, .196, f"Recém-chegados têm mediana de {numero(novos['treinos/semana (mediana)'], 2)} treinos por semana paga e {numero(novos['aberturas do app/mês (mediana)'], 1)} aberturas por mês. Há perfis ativos e pouco ativos dentro do grupo. Vale observar o uso nas primeiras semanas antes de definir o contato.")
        pdf.savefig(fig)
        plt.close(fig)

        fig = pagina("Receita e prioridades de contato", "Valores por contrato vigente e saída observada na coorte de junho", 2)
        texto(fig, .821, f"A receita mensal equivalente soma R$ {numero(base['receita_bruta_mes'], 2)} brutos e R$ {numero(base['receita_liq_mes'], 2)} líquidos de taxas. A conta usa o preço cobrado, incorpora o desconto de entrada e divide anuidades por 12. Uma cobrança revertida integralmente contribuiu com zero.")
        linhas = [[nome, "R$ " + numero(s["receita líquida/mês (R$)"], 2),
                   numero(s["% da receita"], 1) + "%", "R$ " + numero(s["por assinante (R$)"], 2)]
                  for nome, s in grupos.items()]
        tabela(fig, .491, .218, ["Perfil", "Líquido mensal\nequivalente", "% da receita", "Líquido por\nassinante"],
               linhas, [.29, .28, .18, .25])
        titulo(fig, .457, f"{numero(prioridade)} anuais já desligaram a renovação")
        texto(fig, .421, f"Entre {numero(renovam)} anuais Esporádicos e Adormecidos com renovação prevista de outubro a dezembro, filtre a fila pelo vencimento do mês e pelo status vigente. A capacidade é de 1.500 mensagens de WhatsApp e 300 atendimentos de CS por mês. Reserve o contato humano para um subconjunto e mantenha um grupo de controle.")
        titulo(fig, .299, "Inatividade e plano ajudam a ordenar a investigação")
        mensal, anual = risco["mensal"], risco["anual"]
        texto(fig, .263, f"No agrupamento ajustado somente com dados de junho, saíram em julho–setembro {numero(mensal['saidas'])} de {numero(mensal['assinantes'])} Adormecidos mensais ({numero(100 * mensal['taxa'], 1)}%) e {numero(anual['saidas'])} de {numero(anual['assinantes'])} anuais ({numero(100 * anual['taxa'], 1)}%). Os dois planos têm oportunidades diferentes de expiração no trimestre.")
        texto(fig, .153, "Receita equivalente é uma normalização contratual. Saída histórica descreve a coorte observada. O efeito de uma campanha exige teste controlado.", tamanho=9.4)
        texto(fig, .092, "Fontes: notebooks 01–03, resumo de segmentos e enunciado do Case Vitaliza.", tamanho=8.5)
        pdf.savefig(fig)
        plt.close(fig)
    print(f"salvo: {arquivo.relative_to(RAIZ)}")


if __name__ == "__main__":
    gerar()
