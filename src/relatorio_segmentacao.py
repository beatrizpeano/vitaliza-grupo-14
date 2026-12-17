"""Gera saidas/relatorio_segmentacao_vitaliza.docx (Customer Segmentation Report, primeira etapa).

Todos os números vêm de saidas/segmentacao/resumo_segmentos.json (notebook 03) e
saidas/eda/saida_por_variavel.csv (notebook 02). Rode os notebooks antes.
Uso: .venv\\Scripts\\python.exe src\\relatorio_segmentacao.py
"""
import json
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

RAIZ = Path(__file__).resolve().parent.parent
SEG = RAIZ / "saidas" / "segmentacao"
EDA = RAIZ / "saidas" / "eda"
SAIDA = RAIZ / "saidas" / "relatorio_segmentacao_vitaliza.docx"

R = json.loads((SEG / "resumo_segmentos.json").read_text(encoding="utf-8"))
S = R["segmentos"]
BASE = R["base"]
Q = pd.read_csv(EDA / "saida_por_variavel.csv")

ORDEM = ["Ao ar livre", "Em casa", "Esporádicos", "Adormecidos", "Recém-chegados"]
COR = {"Ao ar livre": "2A78D6", "Em casa": "EB6834", "Recém-chegados": "1BAF7A", "Adormecidos": "EDA100", "Esporádicos": "8A5CC7"}
TINTA, TINTA_2, LINHA, FUNDO = "0B0B0B", "52514E", "C3C2B7", "F0EFEC"
LARGURA = Cm(16.5)


# ---------- formatação de números (pt-BR) ----------
def n(x):
    return f"{x:,.0f}".replace(",", ".")


def p(x, casas=0):
    return f"{x:.{casas}f}%".replace(".", ",")


def moeda(x):
    return f"{x:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def d(x, casas=1):
    return f"{x:.{casas}f}".replace(".", ",")


def brl(x):
    return "R$ " + f"{x:,.0f}".replace(",", ".")


def q(var, col):
    return float(Q[(Q["variavel"] == var) & (Q["tipo"] == "numérica")][col].iloc[0])


def cat(var, grupo):
    linha = Q[(Q["variavel"] == var) & (Q["grupo"].astype(str) == grupo)]
    return float(linha["saida"].iloc[0])


# ---------- auxiliares de docx ----------
def sombrear(celula, cor):
    tcPr = celula._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), cor)
    tcPr.append(shd)


def bordas(tabela, cor=LINHA, tamanho=4, internas=True):
    tblPr = tabela._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    lados = ["top", "left", "bottom", "right"] + (["insideH", "insideV"] if internas else [])
    for lado in ["top", "left", "bottom", "right", "insideH", "insideV"]:
        e = OxmlElement(f"w:{lado}")
        if lado in lados:
            e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(tamanho)); e.set(qn("w:color"), cor)
        else:
            e.set(qn("w:val"), "nil")
        b.append(e)
    tblPr.append(b)


def margens_celula(tabela, cm=0.18):
    tblPr = tabela._tbl.tblPr
    m = OxmlElement("w:tblCellMar")
    for lado in ["top", "left", "bottom", "right"]:
        e = OxmlElement(f"w:{lado}")
        e.set(qn("w:w"), str(int(cm * 567))); e.set(qn("w:type"), "dxa")
        m.append(e)
    tblPr.append(m)


def larguras(tabela, cms):
    tabela.autofit = False
    tblPr = tabela._tbl.tblPr
    w = OxmlElement("w:tblW"); w.set(qn("w:w"), str(int(sum(cms) * 567))); w.set(qn("w:type"), "dxa")
    tblPr.append(w)
    lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); tblPr.append(lay)
    for linha in tabela.rows:
        for c, cm in zip(linha.cells, cms):
            c.width = Cm(cm)


def nao_quebrar_linha(tabela):
    depois = {qn(f"w:{x}") for x in ("trHeight", "tblHeader", "tblCellSpacing", "jc", "hidden")}
    for linha in tabela.rows:
        trPr = linha._tr.get_or_add_trPr()
        e = OxmlElement("w:cantSplit")
        seguinte = next((c for c in trPr if c.tag in depois), None)   # o esquema exige cantSplit antes destes
        trPr.insert(list(trPr).index(seguinte), e) if seguinte is not None else trPr.append(e)


def texto(celula, conteudo, negrito=False, tam=9, cor=TINTA, alinhar=None, italico=False):
    celula.text = ""
    par = celula.paragraphs[0]
    par.paragraph_format.space_after = Pt(0)
    if alinhar:
        par.alignment = alinhar
    run = par.add_run(conteudo)
    run.bold, run.italic = negrito, italico
    run.font.size = Pt(tam)
    run.font.color.rgb = RGBColor.from_string(cor)
    return par


def paragrafo(doc, conteudo="", negrito_ini=None, tam=10.5, cor=TINTA, depois=6, italico=False, alinhar=None):
    par = doc.add_paragraph()
    par.paragraph_format.space_after = Pt(depois)
    if alinhar:
        par.alignment = alinhar
    if negrito_ini:
        r = par.add_run(negrito_ini); r.bold = True; r.font.size = Pt(tam); r.font.color.rgb = RGBColor.from_string(cor)
    r = par.add_run(conteudo); r.font.size = Pt(tam); r.italic = italico; r.font.color.rgb = RGBColor.from_string(cor)
    return par


def marcador(doc, conteudo, negrito_ini=None, tam=10.5):
    par = doc.add_paragraph(style="List Bullet")
    par.paragraph_format.space_after = Pt(3)
    if negrito_ini:
        r = par.add_run(negrito_ini); r.bold = True; r.font.size = Pt(tam)
    r = par.add_run(conteudo); r.font.size = Pt(tam)
    return par


def figura(doc, arquivo, legenda, largura=LARGURA):
    par = doc.add_paragraph(); par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.keep_with_next = True
    par.paragraph_format.space_after = Pt(2)
    par.add_run().add_picture(str(arquivo), width=largura)
    paragrafo(doc, legenda, tam=8.5, cor=TINTA_2, depois=10, italico=True)


def campo_pagina(par):
    run = par.add_run()
    for tipo, conteudo in [("begin", None), (None, "PAGE"), ("end", None)]:
        if tipo:
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), tipo); run._r.append(e)
        else:
            e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = conteudo; run._r.append(e)


def tabela_simples(doc, cab, linhas, cms, destaque_col0=None, corpo=WD_ALIGN_PARAGRAPH.CENTER, inteira=True):
    """inteira=False: tabela longa pode continuar na página seguinte, com o cabeçalho repetido (linhas nunca se partem)."""
    t = doc.add_table(rows=1 + len(linhas), cols=len(cab))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    bordas(t); margens_celula(t, 0.12); larguras(t, cms); nao_quebrar_linha(t)
    for j, c in enumerate(cab):
        texto(t.cell(0, j), c, negrito=True, tam=8.5, alinhar=WD_ALIGN_PARAGRAPH.LEFT if j == 0 else corpo)
        sombrear(t.cell(0, j), FUNDO)
    for i, linha in enumerate(linhas, start=1):
        for j, v in enumerate(linha):
            texto(t.cell(i, j), str(v), tam=8.5, negrito=(j == 0),
                  alinhar=WD_ALIGN_PARAGRAPH.LEFT if j == 0 else corpo)
        if destaque_col0:
            cor = destaque_col0.get(linha[0])
            if cor:
                tcPr = t.cell(i, 0)._tc.get_or_add_tcPr()
                bd = OxmlElement("w:tcBorders"); e = OxmlElement("w:left")
                e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "36"); e.set(qn("w:color"), cor)
                bd.append(e); tcPr.append(bd)
    trPr = t.rows[0]._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))   # cabeçalho repete se a tabela continuar
    for linha in (t.rows[:-1] if inteira else t.rows[:2]):   # inteira: tabela toda junta; senão, cabeçalho + 1ª linha
        for c in linha.cells:
            for pp in c.paragraphs:
                pp.paragraph_format.keep_with_next = True
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return t


# ---------- conteúdo das personas (texto qualitativo; números do JSON) ----------
def k(seg, chave):
    return S[seg][chave]


PERSONAS = {
    "Ao ar livre": {
        "persona": "Rafael, o corredor de rua",
        "frase": "“Meu treino é na rua. O app é onde eu registro, acompanho o ritmo e vejo minha evolução.”",
        "valoriza": "Registro com GPS, ver a evolução de ritmo e distância, metas e desafios ligados a provas de rua.",
        "abordagem": [
            ("Mensagem: ", "desafio de corrida com meta (ex.: preparação para uma prova de 5 ou 10 km)."),
            ("Canal: ", "push e e-mail, de custo quase zero. WhatsApp e CS ficam para quem desacelerar."),
            ("Oferta: ", "nenhum desconto por padrão. A baixa saída histórica sugere evitar descontos indiscriminados; o benefício da oferta precisa ser testado."),
            ("Atenção: ", f"os mensais deste grupo saíram {p(k('Ao ar livre', '  só plano mensal (%)'))} no trimestre de referência. Vale acompanhar quem reduz a frequência."),
        ],
    },
    "Em casa": {
        "persona": "Carla, a do treino em casa",
        "frase": "“Encaixo força, HIIT ou yoga quando dá, na sala de casa, seguindo os vídeos.”",
        "valoriza": "Treinos guiados em vídeo, variedade de conteúdo, praticidade de treinar sem sair de casa.",
        "abordagem": [
            ("Mensagem: ", "conteúdo novo e plano de treino personalizado em vídeo (força, HIIT, yoga)."),
            ("Canal: ", "push e e-mail."),
            ("Oferta: ", "plano de treino ou conteúdo personalizado, sem custo direto. Priorizar inicialmente conteúdo sem desconto e avaliar o efeito."),
            ("Atenção: ", "é o grupo de menor risco, e por isso deve receber poucos contatos dos canais com teto."),
        ],
    },
    "Esporádicos": {
        "persona": "Bruno, que treina de vez em quando",
        "frase": "“Ainda corro de vez em quando e registro no app, mas perdi a regularidade.”",
        "valoriza": "Voltar à regularidade: metas pequenas e semanais, lembrete no dia em que costumava treinar, um plano que caiba na rotina.",
        "abordagem": [
            ("Mensagem: ", "meta curta e alcançável (ex.: 2 treinos por semana durante 4 semanas), com lembrete no dia habitual de treino."),
            ("Canal: ", f"push e e-mail para todos. WhatsApp para os {n(k('Esporádicos', 'anuais que renovam em out-dez (n)'))} anuais que renovam em out–dez, começando por quem já desligou a renovação."),
            ("Oferta: ", "nenhum desconto por padrão: plano de treino curto. Pausa ou mês grátis só em teste com grupo de controle."),
            ("Atenção: ", f"{p(k('Esporádicos', 'renovação desligada em 30/09 (%)'))} já desligaram a renovação, mas ainda usam o app. É o grupo em que agir antes de a pessoa parar de vez ainda pode funcionar (hipótese a testar)."),
        ],
    },
    "Recém-chegados": {
        "persona": "Júlia, que acabou de começar",
        "frase": "“Assinei há pouco, estou treinando no ritmo de quem já é da casa, mas ainda estou descobrindo se vale a pena.”",
        "valoriza": "Começar com o pé direito: metas claras, primeiras conquistas e pessoas para seguir.",
        "abordagem": [
            ("Mensagem: ", "boas-vindas com metas para as primeiras semanas, o primeiro desafio e um convite para seguir amigos (a rede deles ainda é pequena)."),
            ("Canal: ", "push e e-mail para todos. WhatsApp para quem parar de treinar nas primeiras semanas."),
            ("Oferta: ", "plano de treino personalizado. No mensal, reforçar o valor antes da segunda e da terceira cobrança."),
            ("Atenção: ", f"os mensais saíram {p(k('Recém-chegados', '  só plano mensal (%)'))} no trimestre, a maior taxa entre os mensais depois dos Adormecidos."),
        ],
    },
    "Adormecidos": {
        "persona": "Marcos, o assinante adormecido",
        "frase": "“Paguei o ano, mas faz tempo que não abro o app.”",
        "valoriza": "Um motivo concreto e fácil para voltar: um plano curto, um desafio de retomada.",
        "abordagem": [
            ("Mensagem: ", "retomada (\"volte com um plano de 4 semanas\"), antes da renovação."),
            ("Canal: ", f"CS (teto de 300/mês) e WhatsApp (1.500/mês) para os {n(k('Adormecidos', 'anuais que renovam em out-dez (n)'))} anuais que renovam em out–dez, priorizando quem já desligou a renovação."),
            ("Oferta: ", "1 mês grátis no anual (R$ 25) ou pausa de até 60 dias, só depois de medir o efeito."),
            ("Atenção: ", "o contato pode lembrar a pessoa de que paga por algo que não usa e acelerar a saída. É preciso testar com grupo de controle antes de escalar."),
        ],
    },
}


def cartao(doc, seg):
    s, pz, cor = S[seg], PERSONAS[seg], COR[seg]
    t = doc.add_table(rows=8, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    bordas(t, cor=cor, tamanho=8, internas=False); margens_celula(t, 0.14); larguras(t, [4.6, 11.9]); nao_quebrar_linha(t)

    topo = t.cell(0, 0).merge(t.cell(0, 1)); sombrear(topo, cor)
    par = texto(topo, seg.upper(), negrito=True, tam=12, cor="FFFFFF" if seg != "Adormecidos" else TINTA)
    r = par.add_run(f"   ·   {pz['persona']}"); r.font.size = Pt(11)
    r.font.color.rgb = RGBColor.from_string("FFFFFF" if seg != "Adormecidos" else TINTA)

    frase = t.cell(1, 0).merge(t.cell(1, 1))
    texto(frase, pz["frase"], italico=True, tam=9, cor=TINTA_2)

    numeros = [(n(s["assinantes"]), "assinantes", p(s["% da base"]) + " da base"),
               (brl(s["receita líquida/mês (R$)"]), "receita líquida/mês", p(s["% da receita"]) + " do total"),
               (p(s["renovação desligada em 30/09 (%)"]), "renovação desligada", "em 30/09/2026"),
               (p(s["saída jul-set de perfis iguais em 30/06 (%)"]), "saíram em jul–set*", f"média da base: {p(100 * BASE['saida_coorte'])}")]
    esq = t.cell(2, 0).merge(t.cell(7, 0)); sombrear(esq, FUNDO)
    esq.text = ""
    for i, (grande, rotulo, sub) in enumerate(numeros):
        pp = esq.paragraphs[0] if i == 0 else esq.add_paragraph()
        pp.paragraph_format.space_after = Pt(0)
        rr = pp.add_run(grande); rr.bold = True; rr.font.size = Pt(13); rr.font.color.rgb = RGBColor.from_string(TINTA)
        pp2 = esq.add_paragraph(); pp2.paragraph_format.space_after = Pt(5)
        r1 = pp2.add_run(rotulo + "\n"); r1.font.size = Pt(8.5); r1.bold = True; r1.font.color.rgb = RGBColor.from_string(TINTA_2)
        r2 = pp2.add_run(sub); r2.font.size = Pt(8); r2.font.color.rgb = RGBColor.from_string(TINTA_2)
    esq.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP

    if seg == "Recém-chegados":
        ritmo = (f"{d(s['treinos/semana (mediana)'])} treinos por semana desde que assinaram (mediana, só o período pago, sem o teste grátis), "
                 f"com diferenças de uso dentro do próprio grupo. ")
    elif seg == "Adormecidos":
        ritmo = (f"{d(s['treinos/semana (mediana)'])} treino por semana (mediana) e {n(s['dias sem treinar (mediana)'])} dias sem treinar. "
                 f"{p(s['sem treino no período pago (%)'])} não treinaram nenhuma vez em jul–set. ")
    elif seg == "Esporádicos":
        ritmo = (f"{d(s['treinos/semana (mediana)'])} treino por semana (mediana), um a cada duas semanas, cerca de {n(s['minutos/semana (mediana)'])} minutos. "
                 f"Último treino há {n(s['dias sem treinar (mediana)'])} dias (mediana). ")
    else:
        ritmo = (f"{d(s['treinos/semana (mediana)'])} treinos por semana (mediana), cerca de {n(s['minutos/semana (mediana)'])} minutos. "
                 f"Último treino há {n(s['dias sem treinar (mediana)'])} {'dia' if s['dias sem treinar (mediana)'] == 1 else 'dias'} (mediana). ")
    tipos = s["top_tipos"].replace("forca", "força").replace("hiit", "HIIT")
    blocos = [
        ("Quem são", f"Tempo de casa mediano de {d(s['tempo de casa em meses (mediana)'])} meses. {p(s['plano anual (%)'])} no plano anual, "
                     f"{p(s['paga pela loja (%)'])} pagam pela loja. Idade mediana de {n(s['idade (mediana)'])} anos, {p(s['mulheres (%)'])} mulheres, "
                     f"{p(s['relógio conectado (%)'])} com relógio conectado."
                     + (f" {p(s['veio por influenciador (%)'])} chegaram por influenciador (o maior índice entre os grupos)." if seg == "Recém-chegados" else "")),
        ("Como treinam", ritmo + f"Principais treinos: {tipos}."),
        ("Relação com o app", f"{d(s['aberturas do app/mês (mediana)'])} aberturas do app por mês (mediana"
                              + ("; inclui o teste grátis no mês da assinatura"
                                 if seg == "Recém-chegados" else "") + "). "
                              f"{d(s['seguidores (média)'])} seguidores e {d(s['posts em 90 dias (média)'])} posts em 90 dias, em média."),
        ("Hipótese de necessidade", pz["valoriza"]),
        ("Risco", f"{p(s['renovação desligada em 30/09 (%)'])} já desligaram a renovação. No trimestre de referência, "
                  f"{p(s['saída jul-set de perfis iguais em 30/06 (%)'])} dos assinantes com este perfil saíram "
                  f"({p(s['  só plano mensal (%)'])} entre os mensais)."
                  + (f" {n(s['anuais que renovam em out-dez (n)'])} anuais renovam em out–dez/2026." if s["anuais que renovam em out-dez (n)"] else "")),
    ]
    for i, (titulo, corpo) in enumerate(blocos, start=2):
        c = t.cell(i, 1); c.text = ""
        pp = c.paragraphs[0]; pp.paragraph_format.space_after = Pt(0)
        pp.paragraph_format.space_after = Pt(3)
        r1 = pp.add_run(titulo + ": "); r1.bold = True; r1.font.size = Pt(8.5); r1.font.color.rgb = RGBColor.from_string(cor if seg != "Adormecidos" else "8A5F00")
        r2 = pp.add_run(corpo); r2.font.size = Pt(8.5)
    c = t.cell(7, 1); c.text = ""
    pp = c.paragraphs[0]; pp.paragraph_format.space_after = Pt(1)
    r1 = pp.add_run("Abordagem sugerida (hipótese a testar no objetivo 6)"); r1.bold = True; r1.font.size = Pt(9)
    r1.font.color.rgb = RGBColor.from_string(cor if seg != "Adormecidos" else "8A5F00")
    for rot, corpo in pz["abordagem"]:
        pp = c.add_paragraph(); pp.paragraph_format.space_after = Pt(0); pp.paragraph_format.left_indent = Cm(0.2)
        a = pp.add_run("▸ " + rot); a.bold = True; a.font.size = Pt(8)
        b = pp.add_run(corpo); b.font.size = Pt(8)
    nao_quebrar_linha(t)
    for linha in t.rows:                       # o cartão inteiro fica numa página só
        for c in linha.cells:
            for pp in c.paragraphs:
                pp.paragraph_format.keep_with_next = True
    nota = doc.add_paragraph(); nota.paragraph_format.space_after = Pt(12)
    rn = nota.add_run("* Saída em jul–set/2026 dos assinantes que, em 30/06/2026, tinham este mesmo perfil (variáveis de abr–jun). Descreve o que aconteceu com perfis parecidos, não é uma previsão.")
    rn.font.size = Pt(7.5); rn.italic = True; rn.font.color.rgb = RGBColor.from_string(TINTA_2)


# ---------- documento ----------
def montar():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.25)
    sec.top_margin, sec.bottom_margin = Cm(2), Cm(2)

    st = doc.styles
    st["Normal"].font.name = "Arial"; st["Normal"].font.size = Pt(10.5)
    st["Normal"].element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
    for nome, tam, antes, depois in [("Title", 24, 0, 4), ("Heading 1", 16, 16, 6), ("Heading 2", 12.5, 12, 4)]:
        s = st[nome]; s.font.name = "Arial"; s.font.size = Pt(tam); s.font.bold = True
        s.font.color.rgb = RGBColor.from_string(TINTA)
        rf = s.element.rPr.rFonts; rf.set(qn("w:ascii"), "Arial"); rf.set(qn("w:hAnsi"), "Arial")
        for att in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            if rf.get(qn(att)) is not None:
                del rf.attrib[qn(att)]
        s.paragraph_format.space_before = Pt(antes); s.paragraph_format.space_after = Pt(depois)
        s.paragraph_format.keep_with_next = True
    st["Title"].font.color.rgb = RGBColor.from_string("184F95")

    rod = sec.footer.paragraphs[0]; rod.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = rod.add_run("Vitaliza · Relatório de segmentação de assinantes · Grupo 13 · página "); r.font.size = Pt(8)
    r.font.color.rgb = RGBColor.from_string(TINTA_2)
    campo_pagina(rod)

    # capa
    doc.add_paragraph("Vitaliza · Customer Segmentation Report", style="Title")
    paragrafo(doc, "Quem são os assinantes pagantes e como usam a Vitaliza", tam=13, cor=TINTA_2, depois=2)
    paragrafo(doc, f"Grupo 13 · Primeira etapa · base de {n(BASE['ativos'])} pagantes ativos em 30/09/2026 · novembro de 2026", tam=9.5, cor=TINTA_2, depois=2)
    paragrafo(doc, "Milena Carvalho, Beatriz Peano, Luisa Hauck e Vitor Lima", tam=9.5, cor=TINTA_2, depois=14)

    # 1. resumo executivo
    doc.add_heading("1. Cinco perfis descrevem o uso da Vitaliza", level=1)
    ad, rc, ar, ec, es = S["Adormecidos"], S["Recém-chegados"], S["Ao ar livre"], S["Em casa"], S["Esporádicos"]
    aa = R["anuais_adormecidos"]
    rv = R["revisao"]; pub = rv["publico_out_dez"]; rcp = rv["recem_por_comportamento"]
    paragrafo(doc, f"Dividimos os {n(BASE['ativos'])} assinantes pagantes ativos em 30/09/2026 em cinco segmentos. Quem tem menos de {BASE['meses_recem']} meses de casa "
                   "forma os Recém-chegados, um estágio de entrada. Os demais foram agrupados só pelo jeito de usar a Vitaliza nos 90 dias até o corte, "
                   "sem usar a informação de quem saiu. A saída entra depois, como segunda camada, para medir o risco de cada grupo.")
    marcador(doc, f" {p(ar['% da base'] + ec['% da base'])} da base treina cerca de duas vezes por semana e abre o app de "
                  f"{d(ec['aberturas do app/mês (mediana)'], 0)} a {d(ar['aberturas do app/mês (mediana)'], 0)} vezes por mês (medianas). O que os separa é a modalidade: "
                  f"Ao ar livre ({p(ar['% treinos ao ar livre (média)'])} dos treinos na rua, sobretudo corrida) e Em casa "
                  f"({p(100 - ec['% treinos ao ar livre (média)'])} em vídeo: força, HIIT e yoga). Juntos, somam {p(ar['% da receita'] + ec['% da receita'])} da receita líquida.",
             "Mais da metade dos assinantes treina com regularidade.")
    marcador(doc, f" Os Esporádicos ({n(es['assinantes'])}, {p(es['% da base'])}) treinam {d(es['treinos/semana (mediana)'])} vez por semana e estão há "
                  f"{n(es['dias sem treinar (mediana)'])} dias sem treinar (mediana); os Adormecidos ({n(ad['assinantes'])}, {p(ad['% da base'])}) estão há "
                  f"{n(ad['dias sem treinar (mediana)'])} dias parados. Os dois grupos concentram a renovação desligada "
                  f"({p(es['renovação desligada em 30/09 (%)'])} e {p(ad['renovação desligada em 30/09 (%)'])}).",
             "Um em cada quatro assinantes treina pouco ou parou.")
    marcador(doc, f" {p(ad['plano anual (%)'])} dos Adormecidos são anuais. Entre os assinantes com esse perfil em 30/06, "
                  f"{p(100 * aa['saida_mensal'])} dos mensais saíram no trimestre seguinte, contra {p(100 * aa['saida_anual'])} dos anuais. Parte da receita do anual vem de "
                  "pessoas que já pararam de usar o app e só ficam até a renovação.", "A saída observada entre Adormecidos foi maior no mensal.")
    marcador(doc, f" {n(es['anuais que renovam em out-dez (n)'])} Esporádicos e {n(ad['anuais que renovam em out-dez (n)'])} Adormecidos anuais renovam entre outubro e dezembro de 2026, "
                  f"e {n(pub['Esporádicos']['ja_desligaram'])} e {n(pub['Adormecidos']['ja_desligaram'])} deles já desligaram a renovação. "
                  "Quem paga pela loja continua assinante entre o aviso de renovação desligada e a expiração: é nesse intervalo que o CRM pode agir.",
             "Há uma janela de ação com data e tamanho conhecidos.")
    marcador(doc, f" Os Recém-chegados ({n(rc['assinantes'])}, {p(rc['% da base'])}) treinam {d(rc['treinos/semana (mediana)'])} vezes por semana desde que assinaram, "
                  f"e abrem menos o app que os grupos engajados ({d(rc['aberturas do app/mês (mediana)'], 0)} vezes por mês) e ainda têm rede pequena. "
                  f"Perfis iguais saíram {p(rc['saída jul-set de perfis iguais em 30/06 (%)'])} no trimestre ({p(rc['  só plano mensal (%)'])} entre os mensais). "
                  f"O grupo não é homogêneo: {p(100 * (rcp['Esporádicos']['% dos Recém-chegados'] + rcp['Adormecidos']['% dos Recém-chegados']))} já treinam como Esporádicos ou Adormecidos. "
                  "A hipótese é que ainda não criaram vínculo com o app, o que o tempo de casa e a rede pequena sugerem, mas não comprovam.",
             "Os Recém-chegados já treinam e têm perfis de uso diferentes.")
    idades = [S[sg]["idade (mediana)"] for sg in ORDEM]; mulheres = [S[sg]["mulheres (%)"] for sg in ORDEM]; loja = [S[sg]["paga pela loja (%)"] for sg in ORDEM]
    marcador(doc, f" Idade mediana ({d(min(idades))} a {d(max(idades))} anos), sexo ({p(min(mulheres))} a {p(max(mulheres))} de mulheres) e canal de cobrança "
                  f"({p(min(loja))} a {p(max(loja))} pagando pela loja) são praticamente iguais nos cinco grupos. Esses atributos não servem para diferenciar a comunicação.",
             "O que não diferencia os grupos.")

    robustez = aa["modelo_ajustado_em_junho"]
    mensais, anuais = robustez["mensal"], robustez["anual"]
    paragrafo(doc, f"Na checagem ajustada somente com os dados de junho, saíram "
                   f"{n(mensais['saidas'])} de {n(mensais['assinantes'])} Adormecidos mensais "
                   f"e {n(anuais['saidas'])} de {n(anuais['assinantes'])} anuais em jul-set. "
                   "A diferença é observacional e os contratos anuais têm menos oportunidades de expirar no trimestre.")
    paragrafo(doc, f"Receita mensal equivalente no corte: R$ {moeda(BASE['receita_bruta_mes'])} bruta "
                   f"e R$ {moeda(BASE['receita_liq_mes'])} líquida de taxas. "
                   "O executivo separado está em saidas/relatorio_executivo_vitaliza.pdf.")
    doc.add_heading("Resumo dos segmentos", level=2)
    linhas = []
    for sg in ORDEM:
        s = S[sg]
        linhas.append([sg, n(s["assinantes"]), p(s["% da base"]), d(s["treinos/semana (mediana)"]), d(s["aberturas do app/mês (mediana)"], 0),
                       n(s["dias sem treinar (mediana)"]), d(s["tempo de casa em meses (mediana)"]), p(s["plano anual (%)"]),
                       p(s["renovação desligada em 30/09 (%)"]), p(s["saída jul-set de perfis iguais em 30/06 (%)"])])
    tabela_simples(doc, ["Segmento", "Assi- nantes", "% base", "Treinos/ sem.*", "Aberturas do app/mês*", "Dias sem treinar", "Meses de casa", "Plano anual",
                         "Renov. desligada", "Saída de perfis iguais**"],
                   linhas, [2.5, 1.5, 1.2, 1.4, 1.7, 1.5, 1.4, 1.4, 1.7, 2.2], destaque_col0=COR)
    paragrafo(doc, "* Medianas, só no período pago dentro dos 90 dias (sem o teste grátis). "
                   f"** Saída em jul–set/2026 dos assinantes que tinham o mesmo perfil em 30/06/2026. Média da base: {p(100 * BASE['saida_coorte'], 1)}. "
                   f"Percentuais arredondados: a soma de % base dá {p(sum(round(S[sg]['% da base']) for sg in ORDEM))} por arredondamento. "
                   "Dias sem treinar: mediana, em dias inteiros.",
              tam=8, cor=TINTA_2, italico=True)

    # 2. EDA
    doc.add_heading("2. O que a análise exploratória mostrou", level=1)
    paragrafo(doc, f"Para ligar comportamento e saída sem usar informação do futuro, pegamos os {n(BASE['ativos_coorte'])} assinantes ativos em 30/06/2026, "
                   f"medimos o comportamento de abril a junho e comparamos com quem saiu de julho a setembro ({p(100 * BASE['saida_coorte'], 1)} da coorte). "
                   "Os padrões abaixo são correlações: mostram o que acompanha a saída, não o que a causa.")
    figura(doc, EDA / "eda_saida_por_uso.png", "Figura 1 · Saída em jul–set por faixa (quintil) de comportamento em abr–jun. Fonte: notebooks/02_eda.ipynb.")
    for a_, b_ in [
        ("Uso e recência são o principal sinal. ", f"Do quinto que menos treinava para o que mais treinava, a saída cai de {p(100 * q('treinos_semana', 'Q1'))} para {p(100 * q('treinos_semana', 'Q5'))}. "
                                                  f"Com aberturas do app, cai de {p(100 * q('sessoes_app_mes', 'Q1'))} para {p(100 * q('sessoes_app_mes', 'Q5'))}. "
                                                  f"Para dias sem treinar, a saída sobe de {p(100 * q('dias_sem_treinar', 'Q1'))} para {p(100 * q('dias_sem_treinar', 'Q5'))}. "
                                                  "Treinos, minutos e dias ativos medem quase a mesma coisa (correlação de 0,84 a 0,96 na base toda). "
                                                  "Já a frequência de treino representa a intensidade de uso, e os dias sem treinar representam a recência: são dimensões relacionadas, "
                                                  "mas não equivalentes, e ambas ajudam a identificar comportamentos distintos."),
        ("A modalidade pesa pouco. ", f"A saída aumenta de {p(100 * q('pct_ar_livre', 'Q1'))} para {p(100 * q('pct_ar_livre', 'Q5'))} entre os quintis de menor e maior "
                                      "participação de treinos ao ar livre. A modalidade quase não tem relação com a intensidade de uso."),
        ("Variáveis de perfil quase não separam quem sai. ", "Idade, nível declarado, região, sexo e engajamento social variam menos de 4 pontos percentuais entre as faixas."),
    ]:
        marcador(doc, b_, a_)
    figura(doc, EDA / "eda_saida_por_perfil.png", "Figura 2 · Saída em jul–set por situação em 30/06 (entre parênteses, número de assinantes).", largura=Cm(14))
    marcador(doc, f" {p(100 * cat('renovacao_desligada', 'True'))} de quem estava com a renovação desligada em 30/06 saiu até setembro, contra "
                  f"{p(100 * cat('renovacao_desligada', 'False'))} de quem estava com ela ligada. Isso não é uma previsão sofisticada: é o primeiro aviso de saída. "
                  "Mesmo assim, ele mostra quem está no intervalo em que ainda dá para agir.", "Renovação desligada é o sinal mais forte.")
    marcador(doc, f" O mensal saiu {p(100 * cat('plano', 'mensal'))} no trimestre, contra {p(100 * cat('plano', 'anual'))} do anual. Os canais da loja e do site ficam "
                  f"próximos ({p(100 * cat('canal_cobranca', 'app_store'))} a {p(100 * cat('canal_cobranca', 'web_cartao'))}).", "Plano pesa mais que canal.")
    figura(doc, EDA / "eda_churn_mensal_plano.png", "Figura 3 · Churn mensal por plano, jan/2025 a set/2026 (série do objetivo 1). A linha pontilhada marca o reajuste do mensal.")
    paragrafo(doc, "No mensal, o churn subiu depois de março de 2026 e chegou ao pico em abril, logo após o reajuste de R$ 34,90 para R$ 39,90. "
                   "No anual, a alta vem de meados de 2025. A coincidência com o reajuste é uma hipótese para o objetivo 2, não uma conclusão.")

    # 3. ponte EDA -> variáveis -> segmentos
    pr = R["preparacao"]
    pv = pr["variaveis"]
    doc.add_heading("3. Da análise exploratória às variáveis", level=1)
    paragrafo(doc, "A EDA serviu para duas coisas: mostrar quais comportamentos acompanham a saída e quais deles medem a mesma coisa. "
                   "Cada padrão virou uma decisão sobre o que entra na segmentação, e cada variável que entrou define pelo menos um dos cinco segmentos (seção 5).", depois=6)
    amp = lambda v: d(q(v, "amplitude_pp"), 0)
    sx = lambda sg, ch: S[sg][ch]
    se = R["sensibilidade"]
    tabela_simples(doc, ["Padrão na EDA", "Decisão de variável", "Onde aparece nos segmentos"], [
        [f"Intensidade de uso é o que mais separa a saída: {p(100 * q('treinos_semana', 'Q1'))} no quinto que menos treina contra {p(100 * q('treinos_semana', 'Q5'))} no que mais treina. "
         f"Treinos, minutos e dias ativos medem o mesmo (Spearman de {d(pr['rho_minutos_dias_ativos'], 2)} a {d(pr['rho_treinos_dias_ativos'], 2)}).",
         "Entram treinos por semana e aberturas do app, medidos só no período pago. Minutos e dias ativos ficam de fora para a intensidade não contar três vezes.",
         f"Separa Esporádicos e Adormecidos ({d(sx('Esporádicos', 'treinos/semana (mediana)'))} e {d(sx('Adormecidos', 'treinos/semana (mediana)'))} treino por semana) dos grupos engajados."],
        [f"Recência é um eixo à parte: anda com o uso só em parte ({d(pv['dias_sem_treinar']['maior_rho'], 2)}) e tem a maior diferença de saída entre faixas "
         f"({p(100 * q('dias_sem_treinar', 'Q1'))} a {p(100 * q('dias_sem_treinar', 'Q5'))}).",
         "Entram dias sem treinar e ritmo recente (treinos dos últimos 30 dias contra o esperado a ritmo constante, que não depende do tempo de casa).",
         f"Separa quem parou de vez (Adormecidos: {n(sx('Adormecidos', 'dias sem treinar (mediana)'))} dias sem treinar) de quem treina pouco (Esporádicos: {n(sx('Esporádicos', 'dias sem treinar (mediana)'))} dias)."],
        [f"Modalidade não depende da intensidade ({d(pv['pct_ar_livre']['maior_rho'], 2)}). A saída aumenta de {p(100 * q('pct_ar_livre', 'Q1'))} para "
         f"{p(100 * q('pct_ar_livre', 'Q5'))} entre os quintis de menor e maior participação de treinos ao ar livre.",
         "Entra % dos treinos ao ar livre.",
         f"Separa Ao ar livre ({p(sx('Ao ar livre', '% treinos ao ar livre (média)'))} na rua) de Em casa ({p(100 - sx('Em casa', '% treinos ao ar livre (média)'))} em vídeo)."],
        [f"Tempo de casa muda a saída sem seguir uma linha reta: varia {amp('tempo_casa_meses')} pontos percentuais entre as faixas.",
         f"Vira regra, fora do k-means: menos de {BASE['meses_recem']} meses de casa = Recém-chegados. Dentro do k-means, o grupo dos novos passaria a medir só o tempo de casa.",
         f"Define os Recém-chegados ({d(sx('Recém-chegados', 'tempo de casa em meses (mediana)'))} mês de casa, contra cerca de 11 nos outros grupos)."],
        [f"Rede social separa pouco a saída (até {amp('seguidores')} pontos entre as faixas) e cresce com o tempo de casa.",
         f"Fica fora do k-means e só descreve as personas. Com ela de volta, {p(100 * se['com_social']['igual'])} ficariam no mesmo segmento.",
         f"Recém-chegados ainda têm rede pequena ({d(sx('Recém-chegados', 'seguidores (média)'))} seguidor em média, contra cerca de 2 nos outros)."],
        [f"Renovação desligada ({p(100 * cat('renovacao_desligada', 'True'))} contra {p(100 * cat('renovacao_desligada', 'False'))}) e plano mensal "
         f"({p(100 * cat('plano', 'mensal'))} contra {p(100 * cat('plano', 'anual'))}) são os sinais mais fortes de saída.",
         "Ficam fora dos grupos de propósito: são situação do contrato, não comportamento, e um grupo de \"quem vai sair\" não diria como falar com cada pessoa.",
         f"Aparecem como risco de cada segmento: {p(sx('Adormecidos', 'renovação desligada em 30/09 (%)'))} dos Adormecidos já desligaram a renovação."],
        ["Idade, sexo, região e nível quase não separam a saída.",
         "Ficam fora dos grupos.",
         "Só descrevem as personas (seção 5)."],
    ], [5.6, 5.3, 5.6], corpo=WD_ALIGN_PARAGRAPH.LEFT, inteira=False)
    paragrafo(doc, "O resultado é uma regra de estágio e cinco variáveis de comportamento, em três eixos:", depois=3)
    for a_, b_ in [("Estágio (regra): ", f"menos de {BASE['meses_recem']} meses de casa = Recém-chegados."),
                   ("Intensidade: ", "treinos por semana e aberturas do app por mês."),
                   ("Recência e ritmo: ", "dias desde o último treino e ritmo recente (acelerou, manteve ou parou)."),
                   ("Modalidade: ", "% dos treinos ao ar livre (corrida, caminhada, pedal) contra vídeo.")]:
        marcador(doc, b_, a_)

    # 4. método
    doc.add_heading("4. Como segmentamos", level=1)
    paragrafo(doc, "Quem: ", tam=10.5).runs[0].bold = True
    doc.paragraphs[-1].add_run(f"os {n(BASE['ativos'])} assinantes pagantes ativos ao fim de 30/09/2026 (regras do objetivo 1, que reproduzem os números do enunciado). "
                               "Comportamento medido nos 90 dias até o corte. Nenhuma informação posterior a 30/09 foi usada.")
    paragrafo(doc, "Em duas etapas. ", tam=10.5).runs[0].bold = True
    doc.paragraphs[-1].add_run(f"Primeiro, os {n(pr['recem_chegados'])} assinantes com menos de {BASE['meses_recem']} meses de casa formam os Recém-chegados, por regra. "
                               f"Depois, o k-means agrupa os outros {n(pr['no_kmeans'])} pelas cinco variáveis de comportamento da seção 3. "
                               "Separar o estágio (regra) do comportamento (k-means) deixa explícito o que define cada grupo.")
    paragrafo(doc, "O que mudou desde a entrega parcial. ", tam=10.5).runs[0].bold = True
    doc.paragraphs[-1].add_run(
        "Na versão anterior, treinos e aberturas do app eram divididos pela janela inteira de 90 dias, mesmo para quem tinha assinado há um mês, e a taxa "
        "\"desde que assinou\" contava os treinos do teste grátis. Com isso, quem acabou de chegar parecia usar pouco, e a taxa corrigida aparecia inflada (2,9 treinos por semana, "
        "\"mais que qualquer outro grupo\", o que estava errado). Agora as duas medidas usam só o período pago. Com as medidas corrigidas, o tempo de casa e o índice social, "
        "que crescem com o tempo, eram o que sustentava o grupo dos novos dentro do k-means, e os grupos ficavam instáveis (sem o índice social, só 68% ficavam no mesmo segmento). "
        "Por isso o tempo de casa virou regra e o índice social saiu do k-means. O efeito colateral útil é um grupo novo, os Esporádicos. "
        f"Um limite ficou: o arquivo de uso do app é mensal, então no mês em que a pessoa começou a pagar entram também as aberturas da semana de teste grátis "
        f"({n(R['revisao']['app_teste']['teste_no_mesmo_mes'])} assinantes, todos Recém-chegados). Para eles, as aberturas do app podem estar um pouco acima do uso pago. Detalhe em decisoes.md.")
    paragrafo(doc, "Como preparamos as variáveis. ", tam=10.5, depois=3).runs[0].bold = True
    doc.paragraphs[-1].add_run("O k-means agrupa por distância, então vazios, valores extremos, escalas diferentes e variáveis repetidas mudam os grupos. "
                               "Nenhum assinante foi excluído; todas as decisões estão registradas em decisoes.md.")
    assim = lambda v: d(pv[v]["assimetria_antes"])
    tabela_simples(doc, ["Tema", "O que encontramos", "O que fizemos", "Efeito"], [
        ["Valores ausentes",
         f"{n(pr['linhas_com_vazio'])} dos {n(pr['no_kmeans'])} assinantes do k-means ({p(100 * pr['linhas_com_vazio'] / pr['no_kmeans'])}) não treinaram no período pago de jul–set "
         "e não têm % ao ar livre nem ritmo recente. As outras 3 variáveis não têm vazios.",
         "% ao ar livre recebe a mediana (a modalidade não pesa para eles); ritmo recente recebe 0 (não houve treino recente).",
         f"A base fica inteira ({n(BASE['ativos'])}). A idade ({n(pr['idade_vazia'])} vazios, incluindo as impossíveis) não forma grupos: só descreve as personas."],
        ["Outliers",
         f"Distribuições muito tortas: dias sem treinar (assimetria {assim('dias_sem_treinar')}), aberturas do app ({assim('sessoes_app_mes')}) e treinos ({assim('treinos_semana')}).",
         f"Escala log em 4 variáveis e teto de 180 dias sem treinar ({n(pr['teto_180'])} assinantes). Ninguém removido.",
         ("Nenhum assinante fica a mais de 3 desvios da média" if pr["linhas_acima_3dp"] == 0 else f"Só {n(pr['linhas_acima_3dp'])} assinantes ficam a mais de 3 desvios da média")
         + ": o k-means não é puxado por poucos casos extremos."],
        ["Padronização",
         "Escalas muito diferentes: de 0 a 1 (% ao ar livre) a 0 a 180 (dias sem treinar).",
         "Cada variável vira média 0 e desvio 1, depois do log.",
         "Nenhuma variável domina só por ter números maiores."],
        ["Alta correlação",
         f"Treinos por semana, minutos por semana e dias ativos medem quase o mesmo (Spearman de {d(pr['rho_minutos_dias_ativos'], 2)} a {d(pr['rho_treinos_dias_ativos'], 2)}). "
         f"Seguidores e seguindo andam juntos ({d(pr['rho_seguidores_seguindo'], 2)}).",
         "Fica só treinos por semana. Seguidores, seguindo e posts viram um índice social, que só descreve as personas.",
         f"Entre as 5 variáveis finais, a maior correlação é {d(pv['treinos_semana']['maior_rho'], 2)} (treinos × aberturas do app), mantida por medir hábitos diferentes. "
         "Sem isso, a intensidade de uso contaria três vezes."],
    ], [2.6, 4.7, 4.6, 4.6], corpo=WD_ALIGN_PARAGRAPH.LEFT, inteira=False)
    paragrafo(doc, f"Dois limites: mesmo com o log, dias sem treinar segue um pouco assimétrica ({d(pv['dias_sem_treinar']['assimetria_depois'])}) por causa do teto, que junta "
                   "no mesmo valor quem parou há 180 dias ou mais e quem não treinou nenhuma vez; % ao ar livre não foi transformada porque já vai de 0 a 1. "
                   "O detalhe por variável está no apêndice.", tam=9, cor=TINTA_2, depois=6)
    st, c2, c4, cs = se["sem_treino"], se["corte_2_meses"], se["corte_4_meses"], se["com_social"]
    paragrafo(doc, f"Testamos três decisões, refazendo a segmentação inteira em cada teste. Com o corte dos Recém-chegados em 2 ou em 4 meses, "
                   f"{p(100 * c2['igual'])} e {p(100 * c4['igual'])} dos assinantes ficam no mesmo segmento: muda sobretudo quem entra ou sai dos Recém-chegados. "
                   f"Os {n(st['n'])} assinantes sem treino no período pago caíram todos em Adormecidos, coerente com zero treino; sem eles, {p(100 * st['igual'])} ficam no mesmo segmento. "
                   f"Com o índice social de volta ao k-means, {p(100 * cs['igual'])} ficam no mesmo segmento: ele saiu por coerência, não por mudar o resultado. "
                   "Esses testes avaliam escolhas de construção; não demonstram estabilidade ao longo do tempo. Detalhe no apêndice.", "Testes de sensibilidade. ", tam=10, depois=8)

    ek = R["escolha_k"]
    sil, cot, kc = ek["silhueta"], ek["cotovelo"], ek["k_cotovelo"]
    ve = lambda k_: 100 * cot[str(k_)]["var_explicada"]
    origem = ek["origem_k3"]
    dono = {c3: max((nm for nm in origem if nm != "Esporádicos"), key=lambda nm: origem[nm][c3]) for c3 in origem["Esporádicos"]}
    vindos = sorted(((v, dono[c3]) for c3, v in origem["Esporádicos"].items()), reverse=True)
    paragrafo(doc, "Quantos grupos? ", tam=10.5).runs[0].bold = True
    doc.paragraphs[-1].add_run(
        f"O k-means agrupa assinantes parecidos, mas o número de grupos é uma escolha. Usamos três leituras, todas nos {n(pr['no_kmeans'])} assinantes do k-means. "
        f"A primeira é o teste do cotovelo (Figura 4): cada grupo a mais deixa os grupos mais compactos, e o cotovelo é o ponto a partir do qual o ganho fica pequeno. "
        f"A curva dobra em {kc} grupos, que explicam {p(ve(kc))} da variação entre assinantes; do 5º grupo em diante, cada grupo acrescenta menos de "
        f"{n(int(ve(kc + 1) - ve(kc)) + 1)} pontos percentuais. A segunda é a silhueta, que mede o quanto cada assinante está mais perto do próprio grupo que do vizinho: "
        f"entre 3 e 8 grupos, ela é maior com 4 ({d(sil['4'], 2)}, contra {d(sil['3'], 2)} com 3). Com 2 grupos ela é ainda maior ({d(sil['2'], 2)}), mas essa divisão só separa quem treina de quem não treina.")
    paragrafo(doc, f"A terceira é o uso no negócio. Com 3 grupos, quem treina pouco mas ainda não parou fica espalhado: {n(vindos[0][0])} junto com {vindos[0][1]}, "
                   f"{n(vindos[1][0])} com {vindos[1][1]} e {n(vindos[2][0])} com {vindos[2][1]}. Com 4, esse grupo aparece sozinho (Esporádicos). É o grupo em que ainda dá "
                   "para agir antes de a pessoa parar de vez, e por isso a separação importa. Aqui os números e o negócio apontam para a mesma escolha.", depois=4)
    paragrafo(doc, f"rodando de novo com outros pontos de partida ou com amostras de 80% dos assinantes, a concordância com o resultado final ficou acima de "
                   f"{d(ek['ari_amostras_min'], 2)} (índice de Rand ajustado, em que 1 é idêntico). Os grupos não dependem do acaso da execução.",
              "A solução é estável: ", depois=8)
    figura(doc, SEG / "seg_cotovelo.png", legenda=f"Figura 4 · Teste do cotovelo nos {n(pr['no_kmeans'])} assinantes com {BASE['meses_recem']} meses ou mais: inércia (soma dos quadrados das distâncias de cada assinante ao centro do seu grupo) de 1 a 10 grupos. "
                                                   f"A linha tracejada liga os extremos; o círculo marca o ponto mais distante dela. Fonte: notebooks/03_segmentacao.ipynb.", largura=Cm(14))

    # 5. segmentos e personas
    doc.add_heading("5. Os cinco segmentos e as personas", level=1)
    paragrafo(doc, "Os quatro grupos de comportamento nascem dos eixos da EDA (Figura 5). A intensidade e a recência separam quem parou de vez (Adormecidos) "
                   "de quem treina pouco (Esporádicos). Entre os engajados, a modalidade separa Ao ar livre de Em casa. Os Recém-chegados vêm da regra do tempo de casa; "
                   "no mapa, aparecem pelo tempo de casa e pela rede pequena, colunas que só descrevem e não formaram os grupos. "
                   "Renovação desligada e plano, que também ficaram fora dos grupos, voltam aqui como medida de risco (Figura 6).", depois=6)
    figura(doc, SEG / "seg_perfil.png", legenda=f"Figura 5 · Quanto cada segmento se afasta da média dos assinantes com {BASE['meses_recem']} meses ou mais, em cada variável "
                                                "(em desvios-padrão). As duas colunas à direita não entram no k-means. Fonte: notebooks/03_segmentacao.ipynb.", largura=Cm(14.5))
    figura(doc, SEG / "seg_tamanho_receita_risco.png", "Figura 6 · Tamanho, receita líquida e saída de perfis iguais no trimestre de referência. A linha tracejada é a média da base.", largura=Cm(15))
    figura(doc, SEG / "seg_modalidade.png", "Figura 7 · Tipos de treino registrados no período pago de jul–set/2026, por segmento.", largura=Cm(13.5))

    doc.add_heading("Quatro leituras para a estratégia", level=2)
    mm = rv["saida_mensal_por_mes_de_casa"]; ep = rv["esporadicos_por_ritmo"]
    acel, est = ep["acelerando (ritmo > 1)"], ep["estável ou caindo (ritmo ≤ 1)"]
    marcador(doc, f" Aplicando aos Recém-chegados os mesmos centros do k-means, {p(100 * rcp['Ao ar livre']['% dos Recém-chegados'])} já treinam como Ao ar livre, "
                  f"{p(100 * rcp['Em casa']['% dos Recém-chegados'])} como Em casa, {p(100 * rcp['Esporádicos']['% dos Recém-chegados'])} como Esporádicos e "
                  f"{p(100 * rcp['Adormecidos']['% dos Recém-chegados'])} como Adormecidos. Os {n(rcp['Esporádicos']['assinantes'] + rcp['Adormecidos']['assinantes'])} "
                  "dos dois últimos perfis são os primeiros a receber atenção no início da assinatura: entre os perfis iguais em 30/06, "
                  f"saíram {p(100 * rcp['Esporádicos']['saída jul-set dos perfis iguais em 30/06'])} dos que treinavam como Esporádicos, contra "
                  f"{p(100 * rcp['Em casa']['saída jul-set dos perfis iguais em 30/06'])} dos que treinavam como Em casa.",
             "Os Recém-chegados não são um grupo só.")
    marcador(doc, f" O corte segue a janela de 90 dias: com menos de 3 meses de casa, a pessoa não tem uma janela inteira de comportamento pago para comparar com os demais. "
                  f"No negócio, o risco do mensal fica alto por mais tempo: saíram {p(100 * min(mm[f]['saida'] for f in ('<1', '1-2', '2-3', '3-4', '4-6')))} a "
                  f"{p(100 * max(mm[f]['saida'] for f in ('<1', '1-2', '2-3', '3-4', '4-6')))} dos mensais em cada faixa até 6 meses de casa, "
                  f"contra {p(100 * mm['6-12']['saida'])} entre 6 e 12 meses e {p(100 * mm['12+']['saida'])} depois de um ano. "
                  "Por isso, as ações de começo de assinatura devem seguir até o 6º mês no plano mensal, mesmo que o segmento termine no 3º.",
             "Por que 3 meses.")
    marcador(doc, f" {p(100 * acel['% dos Esporádicos'])} dos Esporádicos têm ritmo recente acima de 1, mas são os que menos treinam "
                  f"({n(acel['treinos_90d'])} treinos no período, contra {n(est['treinos_90d'])} dos demais), e mais deles já desligaram a renovação "
                  f"({p(100 * acel['renov_off'])} contra {p(100 * est['renov_off'])}). Com tão poucos treinos, dois no último mês já elevam o ritmo. "
                  "Não há sinal de retomada: o ritmo alto vem de poucos treinos, não de volta ao hábito.",
             "Ritmo alto nos Esporádicos não é retomada.")
    marcador(doc, f" {n(pub['total']['renovam_out_dez'])} anuais renovam em out–dez/2026. {n(pub['total']['ja_desligaram'])} já desligaram a renovação, quase todos Esporádicos ou Adormecidos "
                  f"(tabela abaixo). Entre os anuais que renovam, os Esporádicos desligam tanto quanto os Adormecidos ({p(100 * pub['Esporádicos']['% desligada'])} e "
                  f"{p(100 * pub['Adormecidos']['% desligada'])}), mesmo ainda usando o app: o aviso de saída vem antes de a pessoa parar de vez.",
             "Público prioritário com data marcada.")
    tabela_simples(doc, ["Segmento", "Anuais que renovam em out–dez", "Já desligaram a renovação", "Ainda com a renovação ligada", "% desligada"],
                   [[sg, n(pub[sg]["renovam_out_dez"]), n(pub[sg]["ja_desligaram"]), n(pub[sg]["ainda_ligada"]), p(100 * pub[sg]["% desligada"])]
                    for sg in ORDEM if pub[sg]["renovam_out_dez"]] +
                   [["Total", n(pub["total"]["renovam_out_dez"]), n(pub["total"]["ja_desligaram"]), n(pub["total"]["ainda_ligada"]), p(100 * pub["total"]["% desligada"])]],
                   [3.3, 3.4, 3.4, 3.4, 2.5], destaque_col0=COR)

    doc.add_heading("Cartões de persona", level=2)
    paragrafo(doc, "Cada cartão descreve um segmento. O nome e a frase são ilustrativos; os números são do segmento inteiro. "
                   "As abordagens são hipóteses: o efeito de cada mensagem será medido no objetivo 6, com a campanha sorteada de agosto.", tam=9.5, cor=TINTA_2)
    for sg in ORDEM:
        if sg in ("Em casa", "Adormecidos"):           # 1 cartão na pág. da seção, depois 2 por página
            par = doc.add_paragraph(); par.paragraph_format.space_after = Pt(0)
            par.add_run().add_break(WD_BREAK.PAGE)
        cartao(doc, sg)

    # 6. limitações
    doc.add_heading("6. Limitações e próximos passos", level=1)
    for a_, b_ in [
        ("Correlação não é causa. ", "Os segmentos e os padrões descrevem quem sai, não por que sai. O efeito de agir sobre cada grupo só pode ser medido com grupos sorteados, e a campanha de agosto será usada para isso no objetivo 6."),
        ("Risco histórico, não previsão. ", "A saída de \"perfis iguais\" é a do trimestre jul–set. Para classificar os ativos de 30/06, usamos a mesma regra de tempo de casa e a padronização e os centros ajustados em setembro: "
                                           "é uma comparação retrospectiva, não uma previsão que estivesse disponível em junho. O modelo de probabilidade de saída por assinante é o objetivo 4."),
        ("Aberturas do app com o teste grátis. ", f"O uso do app vem por mês. No mês da assinatura, entram as aberturas da semana de teste grátis: "
                                                  f"vale para {n(R['revisao']['app_teste']['teste_no_mesmo_mes'])} Recém-chegados. Os treinos não têm esse problema, porque têm data e hora."),
        ("Texto e imagem ainda não entraram. ", "Objetivos declarados no cadastro, posts, mensagens ao suporte e mapas de calor serão lidos no objetivo 5 e podem refinar as personas."),
        ("Receita mensal equivalente. ", "Usa o valor efetivo da cobrança vinculada ao evento do contrato vigente, com desconto quando aplicado e anuidade dividida por 12. O total líquido desconta a taxa de cobrança. Uma cobrança integralmente revertida teve valor zero. Caixa do mês, lucro e previsão de renovação são outras métricas."),
        ("Dados tratados. ", "Horários do Garmin convertidos de UTC, nomes de treino unificados, idades impossíveis descartadas e registros posteriores ao corte excluídos. Tudo está registrado em decisoes.md."),
    ]:
        marcador(doc, b_, a_)

    # apêndice
    doc.add_heading("Apêndice · Perfil completo e reprodutibilidade", level=1)
    linhas_ap = [("Treinos por semana (mediana)", "treinos/semana (mediana)", d), ("Minutos por semana (mediana)", "minutos/semana (mediana)", lambda v: n(v)),
                 ("Dias sem treinar (mediana)", "dias sem treinar (mediana)", lambda v: n(v)), ("Aberturas do app/mês (mediana)", "aberturas do app/mês (mediana)", d),
                 ("% treinos ao ar livre", "% treinos ao ar livre (média)", p), ("% treinos nos últimos 30 dias", "% treinos nos últimos 30d (média)", p),
                 ("Ritmo recente (mediana; 1 = constante)", "ritmo recente (mediana)", d),
                 ("Tempo de casa, meses (mediana)", "tempo de casa em meses (mediana)", d), ("Seguidores (média)", "seguidores (média)", d),
                 ("Plano anual", "plano anual (%)", p), ("Paga pela loja", "paga pela loja (%)", p), ("Relógio conectado", "relógio conectado (%)", p),
                 ("Idade (mediana)", "idade (mediana)", lambda v: n(v)), ("Mulheres", "mulheres (%)", p), ("Veio por influenciador", "veio por influenciador (%)", p),
                 ("Receita líquida por assinante/mês", "por assinante (R$)", lambda v: "R$ " + d(v, 2)),
                 ("Anuais que renovam em out–dez", "anuais que renovam em out-dez (n)", lambda v: n(v))]
    tabela_simples(doc, ["Indicador"] + ORDEM, [[rot] + [fmt(S[sg][ch]) for sg in ORDEM] for rot, ch, fmt in linhas_ap],
                   [4.5, 2.4, 2.4, 2.4, 2.4, 2.4])
    paragrafo(doc, "Treinos, minutos, aberturas e % nos últimos 30 dias medidos só no período pago. "
                   "Medianas de dias sem treinar e de idade em números inteiros, como no resumo dos segmentos.", tam=8, cor=TINTA_2, italico=True)
    paragrafo(doc, "")
    tit = paragrafo(doc, f"Teste do cotovelo, de 1 a 10 grupos, nos {n(pr['no_kmeans'])} assinantes do k-means (Figura 4)", tam=10.5, depois=3)
    tit.runs[0].bold = True
    tit.paragraph_format.keep_with_next = True
    linhas_cot = []
    for k_ in range(1, 11):
        c_ = cot[str(k_)]
        ganho = "—" if k_ == 1 else d(ve(k_) - ve(k_ - 1)) + " p.p."
        linhas_cot.append([str(k_) + (" (escolhido)" if k_ == kc else ""), n(round(c_["inercia"])), p(ve(k_), 1), ganho, d(c_["dist_reta"], 2)])
    tabela_simples(doc, ["Grupos (k)", "Inércia", "Variação explicada", "Ganho sobre k − 1", "Distância da reta"], linhas_cot,
                   [3.3, 3.3, 3.3, 3.3, 3.3])
    tit = paragrafo(doc, "Preparação das variáveis da segmentação (seção 4)", tam=10.5, depois=3)
    tit.runs[0].bold = True
    tit.paragraph_format.keep_with_next = True
    ROT_VAR = {"treinos_semana": "Treinos por semana", "sessoes_app_mes": "Aberturas do app/mês", "dias_sem_treinar": "Dias sem treinar",
               "ritmo_recente": "Ritmo recente", "pct_ar_livre": "% treinos ao ar livre"}
    linhas_prep = [[ROT_VAR[v], n(c_["vazios"]), "log + padronização" if c_["log"] else "padronização",
                    f"{d(c_['assimetria_antes'])} → {d(c_['assimetria_depois'])}", d(c_["z_max"]),
                    f"{d(c_['maior_rho'], 2)} ({ROT_VAR[c_['par_maior_rho']].lower()})"] for v, c_ in pv.items()]
    tabela_simples(doc, ["Variável", "Vazios", "Transformação", "Assimetria antes → depois", "Maior desvio da média", "Maior correlação (com)"],
                   linhas_prep, [3.4, 1.4, 2.8, 2.6, 2.1, 4.2])
    paragrafo(doc, "Assimetria 0 indica distribuição simétrica; acima de 1, cauda longa. Desvio da média em desvios-padrão, depois da padronização. "
                   "Correlação de Spearman em valor absoluto.", tam=8, cor=TINTA_2, italico=True)
    tit = paragrafo(doc, "Testes de sensibilidade (seção 4)", tam=10.5, depois=3)
    tit.runs[0].bold = True
    tit.paragraph_format.keep_with_next = True
    dest = st["destino_mudam"]
    tabela_simples(doc, ["Teste", "Assinantes", "Índice de Rand ajustado", "Mesmo segmento", "Leitura"], [
        ["Recém-chegados com menos de 2 meses", n(BASE["ativos"]), d(c2["ari"], 2), p(100 * c2["igual"], 1),
         f"{n(c2['recem_chegados'])} Recém-chegados em vez de {n(pr['recem_chegados'])}; os grupos de comportamento se mantêm."],
        ["Recém-chegados com menos de 4 meses", n(BASE["ativos"]), d(c4["ari"], 2), p(100 * c4["igual"], 1),
         f"{n(c4['recem_chegados'])} Recém-chegados; os grupos de comportamento se mantêm."],
        [f"Sem os {n(st['n'])} sem treino", n(BASE["ativos"] - st["n"]), d(st["ari"], 2), p(100 * st["igual"], 1),
         f"{n(st['mudam'])} mudam, sobretudo para Adormecidos ({n(dest['Adormecidos'])})."],
        ["Com o índice social no k-means", n(BASE["ativos"]), d(cs["ari"], 2), p(100 * cs["igual"], 1),
         "Ficou fora por coerência (cresce com o tempo de casa), não por mudar o resultado."],
    ], [3.8, 2.0, 2.5, 2.2, 6.0], corpo=WD_ALIGN_PARAGRAPH.LEFT)
    paragrafo(doc, f"Os {n(st['n'])} assinantes sem treino no período pago (fora os Recém-chegados) estão todos no segmento Adormecidos. "
                   "Em cada teste, a segmentação inteira é refeita (regra + k-means) e os grupos recebem o nome pelas mesmas regras. "
                   "Mesmo segmento: % de assinantes que ficam com o mesmo nome de segmento.",
              tam=8, cor=TINTA_2, italico=True)
    paragrafo(doc, "Como reproduzir: notebooks/01_contar_e_medir_a_base.ipynb (base e regras), notebooks/02_eda.ipynb (variáveis e EDA), "
                   "notebooks/03_segmentacao.ipynb (segmentos) e src/relatorio_segmentacao.py (este documento). As variáveis por assinante são montadas em src/features.py.",
              tam=9, cor=TINTA_2)

    doc.save(SAIDA)
    print(f"salvo: {SAIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    montar()
