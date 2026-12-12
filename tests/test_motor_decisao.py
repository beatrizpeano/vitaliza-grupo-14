import sys
from pathlib import Path

import pandas as pd
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from motor_decisao import decidir


class TestMotorDecisao(unittest.TestCase):

    def setUp(self):
        self.efeitos = pd.read_csv(
            ROOT / "saidas/uplift/efeitos_segmentados.csv"
        )

        self.ltv = pd.read_csv(
            ROOT / "saidas/uplift/ltv_por_plano.csv"
        ).set_index("plano").loc["mensal", "ltv_margem"]

        self.clientes = pd.DataFrame({
            "user_id": range(100),
            "plano": ["mensal"] * 80 + ["anual"] * 20,
            "score_churn": [0.8] * 100,
        })

    def executar(self, **kwargs):
        return decidir(
            self.clientes,
            self.efeitos,
            self.ltv,
            **kwargs,
        )

    def test_anuais_protegidos(self):
        r = self.executar()
        self.assertTrue(
            r.loc[r.plano.eq("anual"), "acao"]
            .eq("nao_contatar").all()
        )

    def test_orcamento(self):
        r = self.executar(orcamento=10)
        self.assertLessEqual(r.custo_reservado.sum(), 10.001)

    def test_orcamento_zero(self):
        r = self.executar(orcamento=0)
        self.assertTrue(r.acao.eq("nao_contatar").all())

    def test_threshold(self):
        r = self.executar(threshold=0.9)
        self.assertTrue(r.acao.eq("nao_contatar").all())

    def test_custo_elevado(self):
        r = self.executar(custo_ia=100)
        self.assertTrue(r.acao.eq("nao_contatar").all())

    def test_sem_duplicidade(self):
        r = self.executar()
        self.assertTrue(r.user_id.is_unique)
        self.assertEqual(len(r), len(self.clientes))

    def test_cupom_resgate_baixo(self):
        r = self.executar(resgate=0.10)
        self.assertTrue(
            r.loc[r.plano.eq("mensal"), "acao"]
            .eq("cupom").all()
        )

    def test_desafio_resgate_alto(self):
        r = self.executar(resgate=1.0)
        self.assertTrue(
            r.loc[r.plano.eq("mensal"), "acao"]
            .eq("desafio").all()
        )

    def test_valor_positivo(self):
        r = self.executar()
        ativos = r[r.acao.ne("nao_contatar")]
        self.assertTrue(
            ativos.valor_incremental.gt(0).all()
        )


if __name__ == "__main__":
    unittest.main()
