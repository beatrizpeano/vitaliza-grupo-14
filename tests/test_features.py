"""Aberturas do app só com meses completos até o corte, com registros sintéticos mínimos."""
from pathlib import Path
import sys
import unittest

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from features import sessoes_app_mes


class SessoesAppTest(unittest.TestCase):
    def setUp(self):
        self.inicio = pd.Series(pd.to_datetime(["2026-01-15", "2026-08-03"]), index=["antiga", "nova"])
        self.uso = pd.DataFrame([
            ("antiga", "2026-06", 30), ("antiga", "2026-07", 60), ("antiga", "2026-08", 900),
            ("antiga", "2026-09", 90), ("nova", "2026-08", 40), ("nova", "2026-09", 20),
        ], columns=["user_id", "mes", "sessoes_app"])

    def test_corte_no_meio_do_mes_exclui_o_mes_corrente(self):
        s = sessoes_app_mes(self.uso, self.inicio, "2026-08-09")
        self.assertAlmostEqual(s["antiga"], (30 + 60 + 0) / 3)  # maio sem uso, junho e julho; agosto fora

    def test_corte_no_fim_do_mes_inclui_o_mes_do_corte(self):
        s = sessoes_app_mes(self.uso, self.inicio, "2026-09-30")
        self.assertAlmostEqual(s["antiga"], (60 + 900 + 90) / 3)
        self.assertAlmostEqual(s["nova"], (40 + 20) / 2)

    def test_sem_mes_completo_pago_fica_vazio(self):
        s = sessoes_app_mes(self.uso, self.inicio, "2026-08-09")
        self.assertTrue(pd.isna(s["nova"]))


if __name__ == "__main__":
    unittest.main()
