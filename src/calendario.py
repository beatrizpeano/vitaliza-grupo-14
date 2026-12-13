"""Calendário de cobrança: próxima data de cobrança depois de uma data de referência.

A cobrança mensal cai no mesmo dia do início pago a cada mês, e a anual no aniversário.
Quando o mês não tem o dia (início em 31, fevereiro com 28 dias), a cobrança cai no último
dia do mês, mas o mês seguinte volta ao dia original: cada data é calculada a partir do
início, nunca a partir da data anterior já ajustada.
"""
import pandas as pd


def proxima_cobranca(inicio, ref, anual):
    """Primeira data de cobrança estritamente posterior a `ref`."""
    inicio, ref = pd.Timestamp(inicio), pd.Timestamp(ref)
    passo = (lambda k: pd.DateOffset(years=k)) if anual else (lambda k: pd.DateOffset(months=k))
    k = ref.year - inicio.year if anual else (ref.year - inicio.year) * 12 + ref.month - inicio.month
    d = inicio + passo(k)
    return d if d > ref else inicio + passo(k + 1)
