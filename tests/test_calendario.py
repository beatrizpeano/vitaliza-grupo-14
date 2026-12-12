"""Confere a próxima data de cobrança, inclusive nos meses curtos."""
from pathlib import Path
import sys
import unittest

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from calendario import proxima_cobranca

T = pd.Timestamp


class CalendarioTest(unittest.TestCase):
    def test_mensal_dia_31_nao_fica_preso_em_fevereiro(self):
        # corte no próprio dia ajustado de fevereiro: a próxima é 31/03, não 28/03
        self.assertEqual(proxima_cobranca("2025-10-31", "2026-02-28", anual=False), T("2026-03-31"))
        self.assertEqual(proxima_cobranca("2025-10-31", "2026-02-27", anual=False), T("2026-02-28"))
        self.assertEqual(proxima_cobranca("2026-01-31", "2026-09-30", anual=False), T("2026-10-31"))

    def test_mensal_dia_comum(self):
        self.assertEqual(proxima_cobranca("2026-03-15", "2026-09-30", anual=False), T("2026-10-15"))
        self.assertEqual(proxima_cobranca("2026-03-15", "2026-09-15", anual=False), T("2026-10-15"))

    def test_anual_e_bissexto(self):
        self.assertEqual(proxima_cobranca("2024-02-29", "2026-02-28", anual=True), T("2027-02-28"))
        self.assertEqual(proxima_cobranca("2024-02-29", "2027-03-01", anual=True), T("2028-02-29"))
        self.assertEqual(proxima_cobranca("2023-10-05", "2026-09-30", anual=True), T("2026-10-05"))


if __name__ == "__main__":
    unittest.main()
