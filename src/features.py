"""Variáveis por assinante pagante ativo numa data de corte.

Uso:
    from features import montar_features
    df = montar_features("2026-09-30")   # ativos ao fim de 30/09/2026, janela jul-set

Frequência e composição dos treinos usam o período pago dentro da janela de 90 dias.
A recência usa todo o histórico até o corte, inclusive eventual teste grátis.
Aberturas do app usam meses de calendário completos até o corte, desde o início pago (até três);
o primeiro mês pode incluir uso anterior ao pagamento, pois a fonte é mensal.

Só usa informação até o fim do dia do corte. Lê dados/brutos/ sem alterar e
dados/processados/assinaturas_periodos.parquet (gerado pelo notebook 01).
"""
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
BRUTOS = RAIZ / "dados" / "brutos"
PROC = RAIZ / "dados" / "processados"

JANELA_DIAS = 90
LIMITE_DIAS_SEM_TREINO = 180

TIPO_PADRAO = {"run": "corrida", "walk": "caminhada", "ride": "pedal", "strength": "forca"}
AR_LIVRE = {"corrida", "caminhada", "pedal"}
VIDEO = {"funcional", "forca", "yoga", "hiit"}
SEXO = {"f": "F", "fem": "F", "feminino": "F", "m": "M", "masc": "M", "masculino": "M"}
REGIAO = {
    "SP": "Sudeste", "RJ": "Sudeste", "MG": "Sudeste", "ES": "Sudeste",
    "PR": "Sul", "SC": "Sul", "RS": "Sul",
    "DF": "Centro-Oeste", "GO": "Centro-Oeste", "MT": "Centro-Oeste", "MS": "Centro-Oeste",
    "BA": "Nordeste", "PE": "Nordeste", "CE": "Nordeste", "MA": "Nordeste", "PB": "Nordeste",
    "RN": "Nordeste", "AL": "Nordeste", "SE": "Nordeste", "PI": "Nordeste",
    "AM": "Norte", "PA": "Norte", "RO": "Norte", "AC": "Norte", "AP": "Norte", "RR": "Norte", "TO": "Norte",
}

_cache = {}


def _ler(nome, **kw):
    if nome not in _cache:
        caminho = BRUTOS / nome
        _cache[nome] = pd.read_parquet(caminho) if caminho.suffix == ".parquet" else pd.read_csv(caminho, **kw)
    return _cache[nome].copy()


def para_brasilia(texto):
    """'AAAA-MM-DDTHH:MM:SSZ' (UTC) ou 'AAAA-MM-DD HH:MM:SS' (Brasília) -> horário de Brasília."""
    utc = texto.str.endswith("Z")
    t = pd.to_datetime(texto.str.rstrip("Z").str.replace("T", " "), format="%Y-%m-%d %H:%M:%S")
    return t.where(~utc, t - pd.Timedelta(hours=3))


def atividades_limpas():
    """Treinos com tipo unificado e horário de Brasília (Garmin vem em UTC sem 'Z')."""
    a = _ler("atividades.parquet")
    a["inicio"] = pd.to_datetime(a["inicio"])
    garmin = a["origem"] == "garmin"
    a.loc[garmin, "inicio"] = a.loc[garmin, "inicio"] - pd.Timedelta(hours=3)
    a["tipo"] = a["tipo"].replace(TIPO_PADRAO)
    a["com_companhia"] = a["treino_com"].fillna("").str.strip().ne("")
    return a


def ativos_no_corte(corte):
    """Assinaturas pagantes ativas ao fim do dia do corte (mesma regra do notebook 01)."""
    p = pd.read_parquet(PROC / "assinaturas_periodos.parquet")
    ativo = (p["inicio_pago"] <= corte) & (p["fim"].isna() | (p["fim"] > corte))
    return p[ativo].copy()


def sessoes_app_mes(uso_mensal, inicio_pago, corte):
    """Média de aberturas do app por mês pago, em até três meses completos até o corte.

    uso_mensal: linhas de uso_mensal.csv (user_id, mes "AAAA-MM", sessoes_app).
    inicio_pago: Series de datas indexada por user_id.
    Num corte no meio do mês, o mês corrente fica de fora: o arquivo é mensal e traria
    aberturas posteriores ao corte. No mês em que assinou, entra o mês inteiro, incluindo
    o teste grátis. Sem nenhum mês completo pago, o valor fica vazio.
    """
    corte = pd.Timestamp(corte)
    fim_de_mes = (corte + pd.Timedelta(days=1)).day == 1
    ultimo = corte.to_period("M") - (0 if fim_de_mes else 1)
    meses = [str(ultimo - k) for k in range(3)]
    ids = inicio_pago.index
    mes_ini = inicio_pago.dt.strftime("%Y-%m")
    um = uso_mensal[uso_mensal["mes"].isin(meses) & uso_mensal["user_id"].isin(ids)]
    um = um[um["mes"] >= um["user_id"].map(mes_ini)]
    n_meses = ((ultimo.year * 12 + ultimo.month) - (inicio_pago.dt.year * 12 + inicio_pago.dt.month) + 1).clip(upper=3)
    n_meses = n_meses.where(n_meses >= 1)
    return um.groupby("user_id")["sessoes_app"].sum().reindex(ids, fill_value=0) / n_meses


def montar_features(corte, janela_dias=JANELA_DIAS):
    corte = pd.Timestamp(corte)
    fim_corte = corte + pd.Timedelta(days=1)              # exclusivo: até 23:59:59 do corte
    ini_janela = fim_corte - pd.Timedelta(days=janela_dias)
    ini_30d = fim_corte - pd.Timedelta(days=30)
    semanas = janela_dias / 7

    base = ativos_no_corte(corte)
    df = base[["user_id", "plano", "canal_cobranca", "tipo_canal", "inicio_pago", "fim"]].set_index("user_id")
    df["tempo_casa_meses"] = (corte - df["inicio_pago"]).dt.days / 30.44
    ids = df.index

    # perfil
    u = _ler("usuarios.csv").set_index("user_id").reindex(ids)
    nasc = pd.to_datetime(u["data_nascimento"])
    idade = (corte - nasc).dt.days / 365.25
    df["idade"] = idade.where(idade.between(14, 90))
    df["sexo"] = u["sexo"].str.strip().str.lower().map(SEXO)
    df["regiao"] = u["uf"].str.strip().str.upper().map(REGIAO)
    df["sistema"] = u["sistema"].str.strip().str.lower()
    df["relogio"] = u["relogio_conectado"]
    df["canal_aquisicao"] = u["canal_aquisicao"]
    o = _ler("onboarding.csv").set_index("user_id").reindex(ids)
    df["nivel"] = o["nivel"]
    df["dias_semana_pretendidos"] = pd.to_numeric(o["dias_por_semana"].str.extract(r"(\d+)")[0], errors="coerce")
    df.loc[~df["dias_semana_pretendidos"].between(1, 7), "dias_semana_pretendidos"] = np.nan

    # treinos na janela, só no período pago: quem assinou há menos de 90 dias tem a janela encurtada,
    # e os treinos do teste grátis (antes de inicio_pago) ficam de fora
    ini_pago = df["inicio_pago"].clip(lower=ini_janela)
    df["dias_assinante_janela"] = (fim_corte - ini_pago).dt.days
    semanas = df["dias_assinante_janela"] / 7
    a = atividades_limpas()
    hist = a[(a["user_id"].isin(ids)) & (a["inicio"] < fim_corte)]
    j = hist[hist["inicio"] >= hist["user_id"].map(ini_pago)]
    g = j.groupby("user_id")
    df["treinos_semana"] = g.size().reindex(ids, fill_value=0) / semanas
    df["minutos_semana"] = g["duracao_min"].sum().reindex(ids, fill_value=0) / semanas
    df["dias_ativos_90d"] = g["inicio"].apply(lambda s: s.dt.normalize().nunique()).reindex(ids, fill_value=0)
    df["pct_ar_livre"] = g["tipo"].apply(lambda s: s.isin(AR_LIVRE).mean()).reindex(ids)
    df["pct_video"] = g["tipo"].apply(lambda s: s.isin(VIDEO).mean()).reindex(ids)
    df["pct_manha"] = g["inicio"].apply(lambda s: s.dt.hour.between(5, 11).mean()).reindex(ids)
    df["pct_com_companhia"] = g["com_companhia"].mean().reindex(ids)
    df["pct_ultimos_30d"] = j[j["inicio"] >= ini_30d].groupby("user_id").size().reindex(ids, fill_value=0) / g.size().reindex(ids)
    # Com mais de 30 dias pagos, 1 é a referência de ritmo constante.
    # Com até 30 dias pagos e algum treino, o índice vale 1 por construção:
    # todo o período pago observado está dentro da janela recente.
    df["ritmo_recente"] = df["pct_ultimos_30d"] / (df["dias_assinante_janela"].clip(upper=30) / df["dias_assinante_janela"])
    ultimo = hist.groupby("user_id")["inicio"].max().reindex(ids)
    df["dias_sem_treinar"] = ((fim_corte - ultimo).dt.days).fillna(LIMITE_DIAS_SEM_TREINO).clip(upper=LIMITE_DIAS_SEM_TREINO)
    df["origem_principal"] = g["origem"].agg(lambda s: s.value_counts().index[0]).reindex(ids)

    # app (uso_mensal): média dos meses completos da janela de 3 meses em que a pessoa já era assinante
    df["sessoes_app_mes"] = sessoes_app_mes(_ler("uso_mensal.csv"), df["inicio_pago"], corte)

    # social
    am = _ler("amizades.csv")
    am = am[pd.to_datetime(am["desde"]) <= corte]
    df["seguidores"] = am.groupby("seguido_id").size().reindex(ids, fill_value=0)
    df["seguindo"] = am.groupby("seguidor_id").size().reindex(ids, fill_value=0)
    fp = _ler("feed_posts.csv")
    fp["t"] = pd.to_datetime(fp["data_hora"])
    fp = fp[(fp["t"] >= ini_janela) & (fp["t"] < fim_corte) & fp["user_id"].isin(ids)]
    df["posts_90d"] = fp.groupby("user_id").size().reindex(ids, fill_value=0)
    df["curtidas_90d"] = fp.groupby("user_id")["curtidas"].sum().reindex(ids, fill_value=0)

    # atrito: suporte e cobrança
    t = _ler("tickets_suporte.csv")
    t["t"] = pd.to_datetime(t["aberto_em"])
    t = t[(t["t"] >= ini_janela) & (t["t"] < fim_corte) & t["user_id"].isin(ids)]
    df["tickets_90d"] = t.groupby("user_id").size().reindex(ids, fill_value=0)
    for cat in ["cancelamento", "cobranca", "tecnico"]:
        df[f"tickets_{cat}_90d"] = t[t["categoria_atendente"] == cat].groupby("user_id").size().reindex(ids, fill_value=0)

    pg = _ler("pagamentos.csv", dtype={"valor": str})
    pg = pg[~pg.drop(columns="pagamento_id").duplicated()]
    pg["t"] = para_brasilia(pg["data_hora"])
    pg = pg[(pg["t"] >= ini_janela) & (pg["t"] < fim_corte) & pg["user_id"].isin(ids)]
    df["cobrancas_recusadas_90d"] = pg[pg["status"] == "recusado"].groupby("user_id").size().reindex(ids, fill_value=0)

    # renovação automática no fim do corte: vale o último evento que liga ou desliga
    ev = _ler("eventos_assinatura.csv")
    ev = ev[ev["user_id"].isin(ids)]
    ev["t"] = para_brasilia(ev["data_hora"])
    liga_desliga = {"assinatura_iniciada": False, "renovacao": False, "renovacao_automatica_religada": False,
                    "renovacao_automatica_desligada": True, "cancelamento_web": True}
    ev = ev[ev["evento"].isin(liga_desliga) & (ev["t"] < fim_corte)].sort_values("t")
    df["renovacao_desligada"] = ev.groupby("user_id")["evento"].last().map(liga_desliga).reindex(ids).fillna(False).astype(bool)

    df["teve_treino_90d"] = df["treinos_semana"] > 0
    df["corte"] = corte
    return df.drop(columns=["inicio_pago", "fim"])
