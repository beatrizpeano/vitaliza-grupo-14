import unittest

from src.business_case_v4 import (
    tamanho_amostra,
    churn_equivalente
)


class TestBusinessCaseV4(unittest.TestCase):

    def test_amostra_central(self):
        self.assertEqual(
            tamanho_amostra(.1167988464, .0405),
            834
        )

    def test_amostra_transferencia(self):
        self.assertEqual(
            tamanho_amostra(.1167988464, .0405*.75),
            1552
        )

    def test_efeito_menor_exige_amostra_maior(self):
        self.assertGreater(
            tamanho_amostra(.1167988464, .0126),
            tamanho_amostra(.1167988464, .0405)
        )

    def test_churn_sem_intervencao(self):
        self.assertAlmostEqual(
            churn_equivalente(0), .066
        )

    def test_churn_com_intervencao(self):
        self.assertLess(
            churn_equivalente(100), .066
        )


if __name__ == "__main__":
    unittest.main()
