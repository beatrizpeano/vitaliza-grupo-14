"""Exercita o vínculo temporal da receita com registros sintéticos mínimos."""
from pathlib import Path
import sys
import unittest

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from receita import receita_no_corte


class ReceitaTest(unittest.TestCase):
    def test_pagamento_vigente_reversoes_e_ambiguidades(self):
        contas = ["cupom", "estorno", "ambigua", "sem_pagamento", "reversao_sem_vinculo"]
        periodos = pd.DataFrame({
            "user_id": contas, "assinatura_id": contas,
            "inicio_pago": pd.Timestamp("2026-09-01"), "fim": pd.NaT,
            "plano": ["anual", "mensal", "mensal", "mensal", "mensal"],
            "canal_cobranca": ["app_store", "web_cartao", "web_pix", "web_cartao", "web_cartao"],
        })
        eventos = periodos[["user_id", "plano", "canal_cobranca"]].assign(
            evento="assinatura_iniciada", data_hora="2026-09-01 10:00:00")
        eventos.loc[eventos.user_id.eq("cupom"), "data_hora"] = "2026-09-02T01:10:00Z"
        eventos = pd.concat([eventos, pd.DataFrame([{
            "user_id": "estorno", "plano": "mensal", "canal_cobranca": "web_cartao",
            "data_hora": "2026-09-01 11:00:00", "evento": "reembolso",
        }])], ignore_index=True)
        pagamentos = pd.DataFrame([
            ("1", "cupom", "2026-09-02T01:30:00Z", "R$ 239,90", "app_store", "aprovado", 1),
            ("2", "cupom", "2026-09-02T01:30:00Z", "R$ 239,90", "app_store", "aprovado", 1),
            ("3", "cupom", "2026-10-02T01:30:00Z", "-239.90", "app_store", "chargeback", 1),
            ("4", "estorno", "2026-09-01 10:30:00", "39.90", "cartao", "aprovado", 2),
            ("5", "estorno", "2026-09-01 10:25:00", "39.90", "cartao", "recusado", 1),
            ("6", "estorno", "2026-09-01 11:00:00", "-39.90", "cartao", "estornado", 1),
            ("7", "ambigua", "2026-09-01 10:34:00", "39.90", "pix_automatico", "aprovado", 1),
            ("8", "ambigua", "2026-09-01 10:35:00", "29.90", "pix_automatico", "aprovado", 1),
            ("9", "reversao_sem_vinculo", "2026-09-01 10:40:00", "39.90", "cartao", "aprovado", 1),
            ("10", "reversao_sem_vinculo", "2026-09-02 11:00:00", "-39.90", "cartao", "chargeback", 1),
        ], columns=["pagamento_id", "user_id", "data_hora", "valor", "metodo", "status", "tentativa"])
        valores, auditoria = receita_no_corte(periodos, eventos, pagamentos, "2026-09-30")
        self.assertEqual(len(valores), 5)
        self.assertEqual(auditoria["duplicatas_pagamentos"], 1)
        self.assertAlmostEqual(valores.loc["cupom", "receita_liq_mes"], 239.90 / 12 * 0.85)
        self.assertEqual(valores.loc["estorno", "receita_liq_mes"], 0)
        self.assertEqual(valores.loc["ambigua", "situacao"], "pagamento ambíguo")
        self.assertEqual(valores.loc["sem_pagamento", "situacao"], "sem pagamento aprovado no dia")
        self.assertEqual(valores.loc["reversao_sem_vinculo", "situacao"], "reversão ambígua")
        self.assertTrue(valores.loc[["ambigua", "sem_pagamento", "reversao_sem_vinculo"], "receita_liq_mes"].isna().all())


if __name__ == "__main__":
    unittest.main()
