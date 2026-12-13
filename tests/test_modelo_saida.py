"""Contrato do lote de scores (src/modelo_saida.py), com dados sintéticos mínimos."""
from pathlib import Path
import json
import sys
import tempfile
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import modelo_saida as ms

POLITICA = {"nome": "teste", "limiar": {"mensal": 0.30, "anual": None}}


def lote_sintetico():
    base = pd.DataFrame({
        "user_id": ["m_alto", "m_baixo", "m_deslig", "a_alto", "a_baixo"],
        "plano": ["mensal", "mensal", "mensal", "anual", "anual"],
        "segmento": ["Adormecidos", "Em casa", "Esporádicos", "Adormecidos", "Ao ar livre"],
        "score_churn": [0.60, 0.10, 0.99, 0.95, 0.01],
        "renovacao_desligada": [False, False, True, False, False],
        "dias_ate_renovacao": [10, 20, 5, 12, 200],
        "renova_60d": [True, True, True, True, False],
    })
    return ms.aplicar_politica(base, POLITICA)[ms.COLUNAS_LOTE]


class PreprocessamentoTest(unittest.TestCase):
    def setUp(self):
        self.treino = pd.DataFrame({"plano": ["mensal", "anual", "mensal"], "renovacao_desligada": [True, False, False],
                                    "idade": [30.0, 40.0, np.nan], "segmento": ["a", "b", "c"], "saiu_60d": [1, 0, 0]})
        self.prep = ms.ajustar_preprocessamento(self.treino)

    def test_colunas_e_ordem_fixas(self):
        self.assertEqual(self.prep["colunas"], ["renovacao_desligada", "idade", "plano_anual", "plano_mensal"])
        self.assertNotIn("segmento", self.prep["colunas_base"])
        X = ms.aplicar_preprocessamento(self.treino, self.prep)
        self.assertEqual(list(X.columns), self.prep["colunas"])
        self.assertEqual(X["renovacao_desligada"].tolist(), [1.0, 0.0, 0.0])

    def test_categoria_nova_vira_zeros_e_e_contada(self):
        novo = pd.DataFrame({"plano": ["trimestral", "mensal"], "renovacao_desligada": [False, True], "idade": [25.0, 50.0],
                             "segmento": ["a", "a"], "saiu_60d": [np.nan, np.nan]})
        X = ms.aplicar_preprocessamento(novo, self.prep)
        self.assertEqual(X.loc[0, ["plano_anual", "plano_mensal"]].tolist(), [0.0, 0.0])
        self.assertEqual(ms.categorias_novas(novo, self.prep), {"plano": 1})

    def test_modelo_e_preprocessamento_salvos_reproduzem_o_score(self):
        import xgboost as xgb
        X = ms.aplicar_preprocessamento(self.treino, self.prep)
        modelo = xgb.XGBClassifier(n_estimators=3, max_depth=2, n_jobs=1, random_state=0).fit(X, [1, 0, 0])
        with tempfile.TemporaryDirectory() as pasta:
            ms.salvar(modelo, self.prep, POLITICA, pasta)
            carregado, prep, politica = ms.carregar(pasta)
        self.assertEqual(prep, json.loads(json.dumps(self.prep)))
        self.assertEqual(politica["limiar"], POLITICA["limiar"])
        np.testing.assert_allclose(carregado.predict_proba(ms.aplicar_preprocessamento(self.treino, prep))[:, 1],
                                   modelo.predict_proba(X)[:, 1], atol=1e-6)


class PoliticaTest(unittest.TestCase):
    def test_elegibilidade(self):
        lote = lote_sintetico().set_index("user_id")
        self.assertTrue(lote.loc["m_alto", "elegivel_oferta_paga"])
        self.assertTrue(lote.loc["m_baixo", "elegivel_acao"])
        self.assertFalse(lote.loc["m_baixo", "elegivel_oferta_paga"])
        self.assertFalse(lote.loc["m_deslig", "elegivel_acao"])
        self.assertEqual(lote.loc["m_deslig", "motivo"], "renovação já desligada")
        self.assertFalse(lote.loc[["a_alto", "a_baixo"], "elegivel_acao"].any())
        self.assertTrue(lote.loc[["a_alto", "a_baixo"], "limiar"].isna().all())

    def test_validar_lote_aceita_o_contrato(self):
        self.assertTrue(ms.validar_lote(lote_sintetico(), n_esperado=5))

    def test_validar_lote_recusa_violacoes(self):
        repetido = pd.concat([lote_sintetico(), lote_sintetico().head(1)], ignore_index=True)
        anual_elegivel = lote_sintetico()
        anual_elegivel.loc[anual_elegivel["user_id"].eq("a_alto"), ["elegivel_acao", "elegivel_oferta_paga"]] = True
        for ruim in [repetido, anual_elegivel, lote_sintetico().head(4), lote_sintetico().drop(columns="motivo")]:
            with self.assertRaises(AssertionError):
                ms.validar_lote(ruim, n_esperado=5)


class VisaoAppTest(unittest.TestCase):
    def test_codigos_sem_user_id_e_chave_consistente(self):
        lote = lote_sintetico()
        app, chave = ms.visao_app(lote, {"esquema": ms.ESQUEMA, "corte": "2026-09-30"})
        self.assertNotIn("user_id", json.dumps(app))
        self.assertEqual([p["codigo"] for p in app["perfis"]][:2], ["CASO-00001", "CASO-00002"])
        self.assertEqual(chave.set_index("codigo").loc["CASO-00001", "user_id"], "m_deslig")
        por_codigo = {p["codigo"]: p for p in app["perfis"]}
        juntos = chave.merge(lote, on="user_id")
        self.assertEqual(len(juntos), len(lote))
        for r in juntos.itertuples():
            self.assertAlmostEqual(por_codigo[r.codigo]["score"], r.score_churn, places=6)
            self.assertEqual(por_codigo[r.codigo]["elegivel_oferta_paga"], r.elegivel_oferta_paga)


if __name__ == "__main__":
    unittest.main()
