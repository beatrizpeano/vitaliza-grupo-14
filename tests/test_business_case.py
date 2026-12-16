import unittest
from src.business_case import load_inputs, simulate

class BusinessCaseTests(unittest.TestCase):

    def setUp(self):
        scenarios, self.ltv = load_inputs()
        self.row = dict(scenarios["base"])
        tratados = int(self.row["desafios"])
        self.row["elegiveis_acao"] = tratados
        self.row["retidos_estimados"] = tratados * float(self.row["efeito_desafio"])

    def run_model(self, **kwargs):
        params = dict(initial=15000, fixed=1000)
        params.update(kwargs)
        return simulate(self.row, self.ltv, **params)

    def test_base_reconciliation(self):
        r, flows = self.run_model()
        self.assertAlmostEqual(r["margem"], sum(f["margem"] for f in flows), places=6)
        self.assertAlmostEqual(r["custo"], 15000 + sum(f["custo"] for f in flows), places=6)
        self.assertAlmostEqual(r["resultado"], r["margem"] - r["custo"], places=6)
        self.assertAlmostEqual(r["roi"], r["resultado"] / r["custo"], places=6)

    def test_budget(self):
        _, flows = self.run_model(months=36)
        self.assertTrue(all(
            r["reserva_crm"] <= 40000 for r in flows
        ))

    def test_maturation(self):
        _, flows = self.run_model()
        self.assertEqual(flows[4]["retidos_maturados"], 0)
        self.assertGreater(flows[5]["retidos_maturados"], 0)

    def test_zero_effect(self):
        r, _ = self.run_model(transfer=0)
        self.assertEqual(r["margem"], 0)

    def test_no_refresh(self):
        _, flows = self.run_model(months=36, refresh=0)
        self.assertLessEqual(
            sum(r["contatos_mensais"] for r in flows),
            float(self.row["elegiveis_acao"])
        )

    def test_pilot_once(self):
        a, _ = self.run_model(pilot_once=True)
        b, _ = self.run_model(pilot_once=False)
        self.assertEqual(a["custo"], b["custo"])

    def test_break_even(self):
        a, _ = self.run_model()
        b, _ = self.run_model(
            fixed=a["custo_fixo_maximo"]
        )
        self.assertAlmostEqual(b["resultado"], 0, places=5)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            self.run_model(transfer=1.1)

    def test_matured_vs_predicted(self):
        r, _ = self.run_model()
        self.assertLess(
            r["retidos_maturados"],
            r["retidos_previstos"]
        )


import unittest

from src.business_case import churn_equivalente
from src.motor_decisao import tamanho_amostra


class TestMetodologia(unittest.TestCase):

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
