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


def perfis_locais(arquivo):
    if not arquivo:
        return DEMO
    with Path(arquivo).open(encoding="utf-8") as f:
        dados = json.load(f)
    if not isinstance(dados, dict) or set(dados) != {"esquema", "modelo", "commit", "corte", "horizonte_dias", "perfis"}:
        raise ValueError("Estrutura do arquivo de scores incompatível.")
    commit = dados["commit"]
    if (dados["esquema"] != 1 or dados["modelo"] != "XGBoost" or dados["corte"] != "2026-09-30"
            or dados["horizonte_dias"] != 60 or not isinstance(commit, str)
            or not re.fullmatch(r"[a-f0-9]{40}", commit) or not isinstance(dados["perfis"], list)):
        raise ValueError("Metadados do modelo incompatíveis com o case.")
    perfis, codigos = [], set()
    for r in dados["perfis"]:
        if not isinstance(r, dict) or set(r) != {"codigo", "segmento", "plano", "score", "limiar"}:
            raise ValueError("Campos inesperados no perfil.")
        codigo = r["codigo"]
        if (not isinstance(codigo, str) or not re.fullmatch(r"CASO-[0-9]{2,6}", codigo)
                or codigo in codigos or r["segmento"] not in SEGMENTOS or r["plano"] not in ("mensal", "anual")):
            raise ValueError("Use códigos de demonstração únicos e perfis do case.")
        codigos.add(codigo)
        score = None if r["score"] is None else numero(r["score"], maximo=D("1"))
        limiar = numero(r["limiar"], maximo=D("1"))
        perfis.append(Perfil(codigo, r["segmento"], r["plano"], score, limiar, "XGBoost " + commit[:7]))
    if not perfis:
        raise ValueError("O arquivo de scores está vazio.")
    return tuple(perfis)
