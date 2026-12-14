import unittest
from src.business_case_v3 import cenarios_reversao

class TestReversao(unittest.TestCase):

    def test_tres_cenarios(self):
        self.assertEqual(len(cenarios_reversao()), 3)

    def test_reversao_crescente(self):
        r = cenarios_reversao()
        self.assertLess(r[0]["margem"], r[1]["margem"])
        self.assertLess(r[1]["margem"], r[2]["margem"])

    def test_custos_constantes(self):
        r = cenarios_reversao()
        for item in r:
            self.assertAlmostEqual(item["custo"], r[0]["custo"])
