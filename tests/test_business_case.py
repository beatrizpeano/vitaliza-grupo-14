import unittest
from dataclasses import replace
from src.business_case import Scenario, simulate

class BusinessCaseTests(unittest.TestCase):
    def setUp(self):
        self.s = Scenario("test")

    def test_no_early_margin(self):
        rows, _ = simulate(self.s)
        self.assertTrue(all(r["margin"] == 0 for r in rows[:6]))
        self.assertGreater(rows[6]["margin"], 0)

    def test_cash_reconciles(self):
        rows, v = simulate(self.s)
        self.assertAlmostEqual(sum(r["net"] for r in rows), v["net"])
        self.assertAlmostEqual(rows[-1]["cumulative"], v["net"])

    def test_no_double_count(self):
        rows, _ = simulate(replace(self.s, refresh=0))
        self.assertLessEqual(sum(r["contacts"] for r in rows),
                             self.s.eligible_pool)

    def test_zero_effect(self):
        _, v = simulate(replace(self.s, transfer=0))
        self.assertEqual(v["benefit"], 0)
        self.assertEqual(v["roi"], -1)

    def test_discount(self):
        _, v = simulate(replace(self.s, annual_discount=0))
        self.assertAlmostEqual(v["npv"], v["net"])

    def test_budget(self):
        with self.assertRaises(ValueError):
            simulate(replace(self.s, reserve=40001))

    def test_initial_cap(self):
        _, v = simulate(replace(self.s, reserve=39975.87))
        self.assertLessEqual(v["committed_initial"], 600000.01)

    def test_survival(self):
        rows, _ = simulate(replace(self.s, waves=1))
        self.assertAlmostEqual(rows[7]["active"],
                               rows[6]["active"]*(1-self.s.churn))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            simulate(replace(self.s, churn=1.1))

    def test_payback_positive(self):
        _, v = simulate(replace(self.s, fixed_initial=100,
            infra=0, extra_monthly=0, campaign_cost=0,
            reserve=0, waves=1))
        self.assertEqual(v["payback"], 6)

    def test_no_payback(self):
        _, v = simulate(self.s)
        self.assertIsNone(v["payback"])

if __name__ == "__main__":
    unittest.main()
