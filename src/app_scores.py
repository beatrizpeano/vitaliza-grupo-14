"""Entrada local versionada dos scores calculados fora do aplicativo."""
import json
import re
from pathlib import Path

from app_decisao import D, Perfil, SEGMENTOS, numero

DEMO = (
    Perfil("DEMO-01", "Esporádicos", "mensal", D(".78"), D(".70"), "Demonstração"),
    Perfil("DEMO-02", "Adormecidos", "anual", D(".82"), D(".40"), "Demonstração"),
    Perfil("DEMO-03", "Em casa", "mensal", D(".42"), D(".70"), "Demonstração"),
    Perfil("DEMO-04", "Recém-chegados", "mensal", None, None, "Demonstração"),
)


def perfis_demo_modelo(politica):
    """Cenários fictícios inspirados nos casos integrados do notebook 04."""
    limiar = numero(politica["limiar"]["mensal"], maximo=D("1"))
    exemplos = (("DEMO-M01", "Adormecidos", D(".65")), ("DEMO-M02", "Em casa", D(".17")))
    return tuple(Perfil(codigo, segmento, "mensal", risco, limiar, "Score fictício · política oficial",
                        politica["nome"], False, True, risco >= limiar)
                 for codigo, segmento, risco in exemplos)


def perfis_locais(arquivo):
    if not arquivo:
        return DEMO
    with Path(arquivo).open(encoding="utf-8") as f:
        dados = json.load(f)
    base = {"esquema", "modelo", "commit", "corte", "horizonte_dias", "perfis"}
    if not isinstance(dados, dict) or set(dados) not in (base, base | {"politica"}):
        raise ValueError("Estrutura do arquivo de scores incompatível.")
    politica = dados.get("politica")
    if "politica" in dados and (not isinstance(politica, str) or not politica):
        raise ValueError("Identificação da política inválida.")
    commit = dados["commit"]
    if (dados["esquema"] != 1 or dados["modelo"] != "XGBoost" or dados["corte"] != "2026-09-30"
            or dados["horizonte_dias"] != 60 or not isinstance(commit, str)
            or not re.fullmatch(r"[a-f0-9]{40}", commit) or not isinstance(dados["perfis"], list)):
        raise ValueError("Metadados do modelo incompatíveis com o case.")
    perfis, codigos = [], set()
    for r in dados["perfis"]:
        campos = {"codigo", "segmento", "plano", "score", "limiar"}
        if politica:
            campos |= {"renovacao_desligada", "elegivel_acao", "elegivel_oferta_paga"}
        if not isinstance(r, dict) or set(r) != campos:
            raise ValueError("Campos inesperados no perfil.")
        codigo = r["codigo"]
        if (not isinstance(codigo, str) or not re.fullmatch(r"CASO-[0-9]{2,6}", codigo)
                or codigo in codigos or not isinstance(r["segmento"], str) or r["segmento"] not in SEGMENTOS or r["plano"] not in ("mensal", "anual")):
            raise ValueError("Use códigos de demonstração únicos e perfis do case.")
        codigos.add(codigo)
        score = None if r["score"] is None else numero(r["score"], maximo=D("1"))
        limiar = None if r["limiar"] is None else numero(r["limiar"], maximo=D("1"))
        renovacao = r.get("renovacao_desligada")
        acao = r.get("elegivel_acao")
        paga = r.get("elegivel_oferta_paga")
        if politica:
            if any(type(v) is not bool for v in (renovacao, acao, paga)):
                raise ValueError("Renovação e elegibilidade devem ser booleanas.")
            # A elegibilidade paga usa o score original. O JSON arredonda o score exibido.
            mensal = r["plano"] == "mensal"
            if (score is None or (limiar is not None) != mensal
                    or acao != (mensal and not renovacao)
                    or (paga and not acao)):
                raise ValueError("Elegibilidade incompatível com o plano, a renovação ou o limiar.")
        elif limiar is None:
            raise ValueError("O formato anterior exige um limiar numérico.")
        perfis.append(Perfil(codigo, r["segmento"], r["plano"], score, limiar, "XGBoost " + commit[:7],
                             politica, renovacao, acao, paga))
    if not perfis:
        raise ValueError("O arquivo de scores está vazio.")
    return tuple(perfis)
