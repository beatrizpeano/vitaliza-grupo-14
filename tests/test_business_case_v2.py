import unittest
from src.business_case_v2 import load_inputs, simulate

class BusinessCaseV2Tests(unittest.TestCase):

    def setUp(self):
        scenarios, self.ltv = load_inputs()
        self.row = scenarios["base"]

    def run_model(self, **kwargs):
        params = dict(initial=15000, fixed=1000)
        params.update(kwargs)
        return simulate(self.row, self.ltv, **params)

    def test_base_reconciliation(self):
        r, _ = self.run_model()
        self.assertAlmostEqual(r["resultado"], 4637.58, places=1)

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
        self.assertLess(a["custo"], b["custo"])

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

if __name__ == "__main__":
    unittest.main()
