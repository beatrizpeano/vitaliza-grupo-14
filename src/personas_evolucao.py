"""Evolução das personas: do Artefato 1 (07/11) à versão final (16/12), com a tabela do Slide 2.

Junta, por persona, o que hoje está espalhado pelo projeto:
- tamanho, comportamento e receita (notebook 03, saidas/segmentacao/perfil_segmentos.csv);
- saída em 60 dias no teste e risco previsto em 30/09 (notebook 04, saidas/modelo/resumo_modelo.json);
- o que o motor faz com cada uma (saidas/decisao/base_por_segmento.csv) e quantos ficam no grupo "não acordar"
  (anuais que já desligaram a renovação; lote de scores de 30/09);
- o efeito exploratório da campanha de agosto nos mensais (saidas/uplift/efeitos_segmentados.csv), como redução da
  saída em p.p. (positivo = a saída caiu com o contato);
- a campanha de agosto entre os anuais que renovavam na janela, separada pela situação da renovação em 09/08
  (por que o grupo "não acordar" fica fora; separação da Luisa na revisão do PR #20);
- sinais de texto e imagem, quando os arquivos locais existem: motivo dos chamados extraído com IA (PR #16)
  e padrão da rota nos mapas de calor (PR #19).

O quadrante Valor × Risco compara cada persona com a base: valor = receita líquida mensal por assinante;
risco = saída em 60 dias no teste de julho.

Uso, na raiz do projeto: python src/personas_evolucao.py
Grava saidas/segmentacao/personas_evolucao.csv, personas_slide2.csv e nao_acordar_campanha.csv (só agregados).
"""
import json
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
SEG = RAIZ / "saidas" / "segmentacao"
PROC = RAIZ / "dados" / "processados"
ORDEM = ["Recém-chegados", "Esporádicos", "Adormecidos", "Ao ar livre", "Em casa"]

# Artefato 1 (entrega parcial, 07/11/2026): k-means único com tempo de casa e índice social, uso dividido pela janela
# inteira de 90 dias. Fonte: saidas/segmentacao/perfil_segmentos.csv no commit 0f47746.
VERSAO_1 = pd.DataFrame({
    "persona": ["Ao ar livre", "Em casa", "Recém-chegados", "Adormecidos"],
    "assinantes": [5624, 4390, 2298, 2441],
    "pct_base": [38.12, 29.76, 15.58, 16.55],
    "treinos_semana": [2.41, 2.26, 0.78, 0.16],
    "dias_sem_treinar": [1.0, 2.0, 2.0, 50.0],
    "tempo_casa_meses": [10.23, 10.23, 0.99, 11.3],
    "receita_por_assinante": [28.50, 28.84, 29.13, 22.97],
    "saida_jul_set_pct": [13.79, 11.20, 21.53, 28.78],
}).assign(versao="1 · Artefato 1 (07/11)")


def perfil_atual(arquivo=SEG / "perfil_segmentos.csv"):
    p = pd.read_csv(arquivo, index_col=0).T
    return pd.DataFrame({
        "persona": p.index,
        "assinantes": p["assinantes"].astype(int).to_numpy(),
        "pct_base": p["% da base"].to_numpy(),
        "treinos_semana": p["treinos/semana (mediana)"].to_numpy(),
        "dias_sem_treinar": p["dias sem treinar (mediana)"].to_numpy(),
        "tempo_casa_meses": p["tempo de casa em meses (mediana)"].to_numpy(),
        "receita_por_assinante": p["por assinante (R$)"].to_numpy(),
        "receita_liquida_mes": p["receita líquida/mês (R$)"].to_numpy(),
        "plano_anual_pct": p["plano anual (%)"].to_numpy(),
        "renovacao_desligada_pct": p["renovação desligada em 30/09 (%)"].to_numpy(),
        "saida_jul_set_pct": p["saída jul-set de perfis iguais em 30/06 (%)"].to_numpy(),
    })


def evolucao(atual):
    """As duas versões lado a lado, com as colunas que existem nas duas."""
    comuns = [c for c in VERSAO_1.columns if c in atual.columns or c == "versao"]
    v2 = atual.assign(versao="2 · depois da devolutiva (10/12)")[comuns]
    return pd.concat([VERSAO_1[comuns], v2], ignore_index=True)


def quadrante(valor, risco, valor_base, risco_base):
    return f"{'alto' if valor >= valor_base else 'baixo'} valor · {'alto' if risco >= risco_base else 'baixo'} risco"


def slide2(atual, resumo, motor, efeitos, chamados=None, mapas=None, valor_base=None, risco_base=None, dormir=None):
    """Uma linha por persona com o que o Slide 2 pede (tamanho, churn, valor, quadrante) e o que o projeto acrescentou."""
    teste, aplic = resumo["por_segmento_teste"], resumo["aplicacao_30_09"]
    risco_base = resumo["teste"]["XGBoost"]["saida_observada"] if risco_base is None else risco_base
    valor_base = (atual["receita_liquida_mes"].sum() / atual["assinantes"].sum()) if valor_base is None else valor_base
    linhas = []
    for _, a in atual.iterrows():
        s = a["persona"]
        risco = teste[s]["saída"]
        m = motor.loc[s] if s in motor.index else pd.Series(dtype=float)
        e = efeitos[(efeitos["segmento"] == s)].set_index("grupo")
        linha = {
            "persona": s, "assinantes": int(a["assinantes"]), "pct_base": a["pct_base"],
            "saida_60d_teste_pct": round(100 * risco, 1), "assinantes_coorte_teste": int(teste[s]["assinantes"]),
            "auc_teste": round(teste[s]["auc_roc"], 3),
            "score_medio_30_09": round(aplic[s]["score_medio"], 3),
            "receita_por_assinante": a["receita_por_assinante"], "tempo_casa_meses": a["tempo_casa_meses"],
            "plano_anual_pct": a["plano_anual_pct"], "renovacao_desligada_pct": a["renovacao_desligada_pct"],
            "quadrante": quadrante(a["receita_por_assinante"], risco, valor_base, risco_base),
            "elegiveis_acao": int(aplic[s]["elegivel_acao"]), "elegiveis_oferta_paga": int(aplic[s]["elegivel_oferta_paga"]),
            "motor_desafio": int(m.get("desafio", 0)), "motor_plano_treino": int(m.get("plano_treino", 0)),
            "campanha_mensal_desafio_reducao_pp": round(100 * e["uplift"].get("desafio", float("nan")), 1),
            "campanha_mensal_cupom_reducao_pp": round(100 * e["uplift"].get("cupom", float("nan")), 1),
        }
        if dormir is not None:
            linha["nao_acordar"] = int(dormir["nao_acordar"].get(s, 0))
        if chamados is not None and s in chamados.index:
            linha.update(chamados.loc[s].to_dict())
        if mapas is not None and s in mapas.index:
            linha.update(mapas.loc[s].to_dict())
        linhas.append(linha)
    out = pd.DataFrame(linhas)
    out["ordem"] = out["persona"].map({p: k for k, p in enumerate(ORDEM)})
    return out.sort_values("ordem").drop(columns="ordem").reset_index(drop=True)


def agregar(tab, resumo, nomes=("Ao ar livre", "Em casa"), rotulo="Regulares (Ao ar livre + Em casa)",
            valor_base=None, risco_base=None):
    """Uma linha que junta personas sem misturar denominadores: tamanho e receita pelos ativos de 30/09;
    saída em 60 dias ponderada pelos assinantes de cada persona na coorte de teste (31/07)."""
    t = tab.set_index("persona").loc[list(nomes)]
    n_teste = pd.Series({p: resumo["por_segmento_teste"][p]["assinantes"] for p in nomes})
    saida = sum(resumo["por_segmento_teste"][p]["saída"] * n_teste[p] for p in nomes) / n_teste.sum()
    receita = (t["receita_por_assinante"] * t["assinantes"]).sum() / t["assinantes"].sum()
    risco_base = resumo["teste"]["XGBoost"]["saida_observada"] if risco_base is None else risco_base
    linha = {"persona": rotulo, "assinantes": int(t["assinantes"].sum()), "pct_base": round(t["pct_base"].sum(), 2),
             "saida_60d_teste_pct": round(100 * saida, 1), "assinantes_coorte_teste": int(n_teste.sum()),
             "receita_por_assinante": round(receita, 2)}
    if valor_base is not None:
        linha["quadrante"] = quadrante(receita, saida, valor_base, risco_base)
    return linha


def nao_acordar(lote):
    """Por persona: anuais que já desligaram a renovação, o grupo "não acordar" (sem contato)."""
    g = lote[lote["plano"].eq("anual") & lote["renovacao_desligada"]]
    return pd.DataFrame({"nao_acordar": g.groupby("segmento").size()})


def campanha_por_renovacao(d):
    """Saída sem e com contato nos anuais da campanha, pela situação da renovação em 09/08 (Fisher exato).

    d: uma linha por anual que renovava na janela, com grupo (controle, conteudo, desafio, cupom), churn,
    renovacao_desligada e segmento.
    """
    from scipy.stats import fisher_exact
    recortes = [("renovação já desligada", d["renovacao_desligada"].eq(True), None),
                ("renovação já desligada · Adormecidos", d["renovacao_desligada"].eq(True) & d["segmento"].eq("Adormecidos"), None),
                ("renovação já desligada · Esporádicos", d["renovacao_desligada"].eq(True) & d["segmento"].eq("Esporádicos"), None),
                ("renovação ligada", d["renovacao_desligada"].eq(False), None),
                ("renovação ligada · Adormecidos", d["renovacao_desligada"].eq(False) & d["segmento"].eq("Adormecidos"), None),
                ("todos · Ao ar livre", d["segmento"].eq("Ao ar livre"), "desafio")]
    linhas = []
    for nome, filtro, acao in recortes:
        x = d[filtro]
        ctl = x[x["grupo"].eq("controle")]["churn"]
        trat = x[x["grupo"].eq(acao)]["churn"] if acao else x[x["grupo"].ne("controle")]["churn"]
        k0, n0, k1, n1 = int(ctl.sum()), len(ctl), int(trat.sum()), len(trat)
        if not (n0 and n1):
            continue
        linhas.append({"recorte": nome, "contato": acao or "qualquer", "saidas_controle": k0, "n_controle": n0,
                       "saida_controle_pct": round(100 * k0 / n0, 1), "saidas_contato": k1, "n_contato": n1,
                       "saida_contato_pct": round(100 * k1 / n1, 1),
                       "p_fisher": round(fisher_exact([[k0, n0 - k0], [k1, n1 - k1]])[1], 2)})
    return pd.DataFrame(linhas)


def anuais_da_campanha():
    """Anuais da campanha de agosto que renovavam entre 10/08 e 30/09, com segmento e renovação em 09/08.

    Mesma base de src/uplift_segmentado.py; pede segmentos_corte_2026-08-09 e features_corte_2026-08-09
    (src/segmentacao_historica.py).
    """
    inicio, fim = pd.Timestamp("2026-08-10"), pd.Timestamp("2026-09-30")
    c = pd.read_csv(RAIZ / "dados" / "brutos" / "campanha_ago26.csv")
    p = pd.read_parquet(PROC / "assinaturas_periodos.parquet")
    ativos = p[p["inicio_pago"].le(inicio) & (p["fim"].isna() | p["fim"].ge(inicio))]
    d = c.merge(ativos[["user_id", "plano", "inicio_pago", "fim"]], on="user_id", how="left", validate="one_to_one")
    d = d.join(pd.read_parquet(PROC / "segmentos_corte_2026-08-09.parquet"), on="user_id")          .join(pd.read_parquet(PROC / "features_corte_2026-08-09.parquet")[["renovacao_desligada"]], on="user_id")

    def renovacao(i):
        r = i + pd.DateOffset(years=inicio.year - i.year)
        return r if r >= inicio else i + pd.DateOffset(years=inicio.year - i.year + 1)

    d = d[d["plano"].eq("anual") & d["inicio_pago"].map(renovacao).between(inicio, fim)].copy()
    d["churn"] = d["fim"].between(inicio, fim)
    return d


def sinais_chamados(segmentos, corte="2026-09-30"):
    """Por persona: % com chamado nos 90 dias até o corte e motivo mais comum, pela extração com IA (PR #16)."""
    cache = PROC / "extracao" / "extracao_tickets.csv"
    if not cache.is_file():
        return None
    import hashlib
    import re
    t = pd.read_csv(RAIZ / "dados" / "brutos" / "tickets_suporte.csv")
    t["t"] = pd.to_datetime(t["aberto_em"])
    norm = t["texto_cliente"].map(lambda x: re.sub(r"\s+", " ", str(x).strip().lower()))
    t["id_texto"] = norm.map(lambda x: hashlib.sha1(x.encode("utf-8")).hexdigest()[:10])
    fim = pd.Timestamp(corte) + pd.Timedelta(days=1)
    j = t[(t["t"] >= fim - pd.Timedelta(days=90)) & (t["t"] < fim)]
    j = j.merge(pd.read_csv(cache)[["id_texto", "motivo"]], on="id_texto").join(segmentos, on="user_id", how="inner")
    total = segmentos.value_counts()
    return pd.DataFrame({
        "chamado_90d_pct": (j.groupby("segmento")["user_id"].nunique() / total * 100).round(1),
        "motivo_chamado_principal": j.groupby("segmento")["motivo"].agg(lambda s: s.value_counts().index[0]),
    })


def sinais_mapas(segmentos, data="2026-09-30"):
    """Por persona: % com mapa de calor e medianas da rota (PR #19)."""
    arq = PROC / "imagens" / "medidas_mapas.csv"
    if not arq.is_file():
        return None
    px = pd.read_csv(arq)
    px = px[px["data"].eq(data)].join(segmentos, on="user_id", how="inner")
    total = segmentos.value_counts()
    g = px.groupby("segmento")
    return pd.DataFrame({"com_mapa_pct": (g.size() / total * 100).round(1),
                         "mapa_trechos_mediana": g["trechos"].median(),
                         "mapa_calor_medio": g["calor_medio"].median().round(3)})


def main():
    atual = perfil_atual()
    resumo = json.loads((RAIZ / "saidas" / "modelo" / "resumo_modelo.json").read_text(encoding="utf-8"))
    motor = pd.read_csv(RAIZ / "saidas" / "decisao" / "base_por_segmento.csv", index_col=0)
    u = pd.read_csv(RAIZ / "saidas" / "uplift" / "efeitos_segmentados.csv")
    efeitos = u[u["janela"].eq("2026-08-10") & u["recorte"].eq("plano_segmento") & u["plano"].eq("mensal")]
    segmentos = pd.read_parquet(PROC / "segmentos_corte_2026-09-30.parquet")["segmento"]
    lote = pd.read_parquet(PROC / "scores_corte_2026-09-30.parquet")
    tab = slide2(atual, resumo, motor, efeitos, sinais_chamados(segmentos), sinais_mapas(segmentos), dormir=nao_acordar(lote))
    valor_base = atual["receita_liquida_mes"].sum() / atual["assinantes"].sum()
    tab = pd.concat([tab, pd.DataFrame([agregar(tab, resumo, valor_base=valor_base)])], ignore_index=True)
    ev = evolucao(atual)
    SEG.mkdir(parents=True, exist_ok=True)
    ev.to_csv(SEG / "personas_evolucao.csv", index=False)
    tab.to_csv(SEG / "personas_slide2.csv", index=False)
    print(ev.to_string(index=False))
    print(tab.T.to_string())
    if (PROC / "segmentos_corte_2026-08-09.parquet").is_file():
        anuais = anuais_da_campanha()
        camp = campanha_por_renovacao(anuais)
        camp.to_csv(SEG / "nao_acordar_campanha.csv", index=False)
        print(f"anuais que renovavam na janela: {len(anuais)} "
              f"(sem a situação da renovação em 09/08: {int(anuais['renovacao_desligada'].isna().sum())})")
        print(camp.to_string(index=False))
    else:
        print("nao_acordar_campanha.csv não gerado: falta a segmentação de 09/08; rode antes python src/segmentacao_historica.py")


if __name__ == "__main__":
    main()
