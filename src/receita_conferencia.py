"""Estimativa mensal equivalente dos ativos, pelo último pagamento aprovado.
Não é caixa do mês, receita contábil reconhecida ou margem de contribuição.
"""
import pandas as pd

TAXAS = {'app_store': .15, 'google_play': .15, 'cartao': .035, 'pix_automatico': .0099}
PRECO = {'mensal': 39.90, 'anual': 299.90 / 12}
CANAL = {'app_store': .15, 'google_play': .15, 'web_cartao': .035, 'web_pix': .0099}


def valor_numerico(s):
    s = s.astype(str).str.replace('R$', '', regex=False).str.strip()
    br = s.str.contains(',', regex=False)
    s.loc[br] = s.loc[br].str.replace('.', '', regex=False).str.replace(',', '.', regex=False)
    return pd.to_numeric(s, errors='raise')


def calcular_receita(ativos, pagamentos, corte='2026-09-30'):
    """Retorna indicadores individuais e auditoria. ativos tem índice user_id.
    Contrato atual informa a periodicidade; pagamento informa valor e meio efetivos.
    Sem vínculo de estorno com cobrança original, casos com reversão posterior
    ao último aprovado são marcados para conciliação e não estimados.
    """
    if not ativos.index.is_unique:
        raise ValueError('Ativos: user_id duplicado')
    p = pagamentos.copy()
    auditoria = {'pagamentos_originais': len(p), 'ativos': len(ativos)}
    p = p.drop_duplicates(subset=[c for c in p.columns if c != 'pagamento_id'])
    auditoria['pagamentos_apos_deduplicacao'] = len(p)
    if p.pagamento_id.duplicated().any():
        raise ValueError('pagamento_id conflitante após deduplicação')
    p['valor'] = valor_numerico(p.valor)
    utc = p.data_hora.str.endswith('Z')
    p['t'] = pd.to_datetime(p.data_hora.str.rstrip('Z').str.replace('T', ' ', regex=False))
    p.loc[utc, 't'] -= pd.Timedelta(hours=3)
    limite = pd.Timestamp(corte) + pd.Timedelta(days=1)
    p = p[p.t < limite]
    auditoria['pagamentos_ate_corte'] = len(p)
    p = p[p.user_id.isin(ativos.index)]
    auditoria['pagamentos_dos_ativos'] = len(p)
    aprovados = p[(p.status == 'aprovado') & (p.valor > 0)].sort_values(['t', 'pagamento_id'])
    ultimo = aprovados.drop_duplicates('user_id', keep='last').set_index('user_id')
    d = ativos[['plano', 'canal_cobranca']].join(ultimo[['valor', 'metodo', 't']], validate='one_to_one')
    reversoes = p[p.status.isin(['estornado', 'chargeback'])].groupby('user_id').t.max()
    d['reversao_pendente'] = reversoes.reindex(d.index).ge(d.t)
    d['taxa'] = d.metodo.map(TAXAS)
    d['divisor'] = d.plano.map({'mensal': 1, 'anual': 12})
    # Cobranças fora de um ciclo nominal são sinalizadas, sem carregar preço antigo.
    fim_ciclo = pd.Series(pd.NaT, index=d.index, dtype='datetime64[ns]')
    for plano, meses in [('mensal', 1), ('anual', 12)]:
        m = d.plano.eq(plano) & d.t.notna()
        fim_ciclo.loc[m] = d.loc[m, 't'].map(lambda t: t + pd.DateOffset(months=meses))
    d['ciclo_vigente'] = fim_ciclo.gt(pd.Timestamp(corte))
    d['elegivel'] = d.valor.notna() & d.taxa.notna() & d.divisor.notna() & d.ciclo_vigente & ~d.reversao_pendente
    d['preco_cheio_liq_mes'] = d.plano.map(PRECO) * (1-d.canal_cobranca.map(CANAL))
    d['equivalente_liq_mes'] = (d.valor / d.divisor * (1-d.taxa)).where(d.elegivel)
    d['diferenca_mes'] = d.equivalente_liq_mes - d.preco_cheio_liq_mes
    auditoria.update({'estimados': int(d.elegivel.sum()), 'sem_estimativa': int((~d.elegivel).sum()),
                      'reversao_pendente': int(d.reversao_pendente.sum()),
                      'preco_cheio_mes_base': float(d.preco_cheio_liq_mes.sum()),
                      'preco_cheio_mes_comparavel': float(d.loc[d.elegivel,'preco_cheio_liq_mes'].sum()),
                      'equivalente_mes_comparavel': float(d.equivalente_liq_mes.sum(min_count=1)),
                      'diferenca_mes_comparavel': float(d.diferenca_mes.sum(min_count=1))})
    return d, auditoria
