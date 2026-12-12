"""Receita mensal equivalente do contrato vigente na data de corte."""
import pandas as pd


METODOS = {"app_store": "app_store", "google_play": "google_play",
           "cartao": "web_cartao", "pix_automatico": "web_pix"}
TAXAS_BPS = {"app_store": 1500, "google_play": 1500, "web_cartao": 350, "web_pix": 99}
MESES_PLANO = {"mensal": 1, "anual": 12}


def data_brasilia(values):
    utc = values.str.endswith("Z", na=False)
    local = pd.to_datetime(values.where(~utc), format="mixed")
    lojas = pd.to_datetime(values.where(utc), format="mixed", utc=True)
    return local.fillna(lojas.dt.tz_convert("America/Sao_Paulo").dt.tz_localize(None))


def receita_no_corte(periodos, eventos, pagamentos, corte):
    """Vincula o evento contratual mais recente à cobrança aprovada do mesmo dia.

    A fonte de pagamentos não fornece ID do contrato. O vínculo exige conta, canal,
    data local e um evento do plano vigente. Ambiguidades ficam sem receita apurada.
    """
    dia = pd.Timestamp(corte).normalize()
    limite = dia + pd.Timedelta(days=1)
    ativos = periodos.loc[
        periodos.inicio_pago.le(dia) & (periodos.fim.isna() | periodos.fim.gt(dia)),
        ["assinatura_id", "user_id", "inicio_pago", "plano", "canal_cobranca"],
    ].copy()
    if ativos.user_id.duplicated().any() or ativos.assinatura_id.duplicated().any():
        raise ValueError("Mais de um contrato vigente para a mesma conta ou assinatura")
    if not ativos.plano.isin(MESES_PLANO).all() or not ativos.canal_cobranca.isin(TAXAS_BPS).all():
        raise ValueError("Plano ou canal vigente sem regra financeira")

    cobrancas = pagamentos.drop_duplicates(
        subset=["user_id", "data_hora", "valor", "metodo", "status", "tentativa"]
    ).copy()
    duplicatas = len(pagamentos) - len(cobrancas)
    if cobrancas.pagamento_id.duplicated().any():
        raise ValueError("Um ID de pagamento possui registros conflitantes")
    cobrancas["quando"] = data_brasilia(cobrancas.data_hora)
    cobrancas["dia"] = cobrancas.quando.dt.normalize()
    cobrancas["canal_cobranca"] = cobrancas.metodo.map(METODOS)
    valor = cobrancas.valor.str.replace("R$", "", regex=False).str.strip().str.replace(",", ".", regex=False)
    if not valor.str.fullmatch(r"-?\d+\.\d{2}", na=False).all():
        raise ValueError("Formato monetário inválido")
    cobrancas["centavos"] = valor.str.replace(".", "", regex=False).astype("int64")
    cobrancas = cobrancas[cobrancas.quando.lt(limite)]

    vigencias = eventos.loc[eventos.evento.isin(["assinatura_iniciada", "renovacao"]),
                           ["user_id", "plano", "canal_cobranca", "data_hora"]].copy()
    vigencias["evento_em"] = data_brasilia(vigencias.data_hora)
    vigencias = vigencias.merge(ativos, on=["user_id", "plano", "canal_cobranca"], validate="many_to_one")
    vigencias = vigencias.loc[vigencias.evento_em.lt(limite) & vigencias.evento_em.ge(vigencias.inicio_pago)]
    ultimo = vigencias.groupby("user_id")["evento_em"].max().rename("evento_em").reset_index()
    referencia = ativos.merge(ultimo, on="user_id", how="left", validate="one_to_one")
    referencia["dia"] = referencia.evento_em.dt.normalize()

    aprovadas = cobrancas.loc[cobrancas.status.eq("aprovado") & cobrancas.centavos.gt(0)]
    candidatos = referencia.merge(aprovadas, on=["user_id", "canal_cobranca", "dia"], validate="one_to_many")
    contagem = candidatos.groupby("user_id").size()
    unicos = candidatos.loc[candidatos.user_id.map(contagem).eq(1)]
    confirmadas = referencia.merge(
        unicos[["user_id", "pagamento_id", "quando", "centavos"]], on="user_id",
        how="left", validate="one_to_one",
    )

    reversoes = cobrancas.loc[cobrancas.status.isin(["estornado", "chargeback"]) & cobrancas.centavos.lt(0),
                              ["user_id", "canal_cobranca", "quando", "centavos", "status"]].copy()
    reversoes["centavos"] = -reversoes.centavos
    confrontos = unicos[["user_id", "canal_cobranca", "quando", "centavos"]].merge(
        reversoes, on=["user_id", "canal_cobranca", "centavos"], suffixes=("_pago", "_reversao"))
    confrontos = confrontos.loc[confrontos.quando_reversao.ge(confrontos.quando_pago)]
    eventos_reversao = eventos.loc[eventos.evento.isin(["reembolso", "chargeback"]),
                                   ["user_id", "canal_cobranca", "data_hora", "evento"]].copy()
    eventos_reversao["quando_reversao"] = data_brasilia(eventos_reversao.data_hora)
    eventos_reversao["status"] = eventos_reversao.evento.replace({"reembolso": "estornado"})
    chaves_reversao = ["user_id", "canal_cobranca", "quando_reversao", "status"]
    reversoes_correspondentes = confrontos.merge(
        eventos_reversao[chaves_reversao].drop_duplicates(), on=chaves_reversao, validate="many_to_one")
    no_mesmo_dia = reversoes_correspondentes.quando_reversao.dt.normalize().eq(
        reversoes_correspondentes.quando_pago.dt.normalize())
    confirmadas_reversoes = reversoes_correspondentes.loc[no_mesmo_dia, "user_id"]
    reversao_unica = confrontos.groupby("user_id").size().eq(1)
    confirmadas_reversoes = confirmadas_reversoes.loc[confirmadas_reversoes.map(reversao_unica)]
    confirmadas["situacao"] = "confirmado"
    confirmadas.loc[confirmadas.evento_em.isna(), "situacao"] = "sem evento elegível"
    sem_pagamento = confirmadas.evento_em.notna() & confirmadas.pagamento_id.isna()
    confirmadas.loc[sem_pagamento, "situacao"] = "sem pagamento aprovado no dia"
    confirmadas.loc[confirmadas.user_id.map(contagem).gt(1), "situacao"] = "pagamento ambíguo"
    confirmadas.loc[confirmadas.user_id.isin(confrontos.user_id), "situacao"] = "reversão ambígua"
    revertida = confirmadas.user_id.isin(confirmadas_reversoes)
    confirmadas.loc[revertida, "situacao"] = "cobrança integralmente revertida"
    elegivel = confirmadas.situacao.eq("confirmado")
    bruto = confirmadas.centavos.where(elegivel) / 100 / confirmadas.plano.map(MESES_PLANO)
    bruto = bruto.mask(revertida, 0)
    confirmadas["receita_bruta_mes"] = bruto
    confirmadas["receita_liq_mes"] = bruto * (1 - confirmadas.canal_cobranca.map(TAXAS_BPS) / 10_000)
    return confirmadas.set_index("user_id"), {
        "pagamentos_brutos": len(pagamentos),
        "duplicatas_pagamentos": duplicatas,
        "pagamentos_deduplicados": len(pagamentos) - duplicatas,
        "pagamentos_ate_corte": len(cobrancas),
        "eventos_vigentes_ate_corte": len(vigencias),
        "eventos_vinculados": int(referencia.evento_em.notna().sum()),
        "candidatos_aprovados": len(candidatos),
        "situacoes": confirmadas.situacao.value_counts().to_dict(),
    }
