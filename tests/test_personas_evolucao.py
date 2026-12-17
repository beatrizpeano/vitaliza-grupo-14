"""Tabela das personas com dados sintéticos."""
from pathlib import Path
import sys
import unittest

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import personas_evolucao as pe


def atual():
    return pd.DataFrame({"persona": ["Recém-chegados", "Ao ar livre"], "assinantes": [100, 300], "pct_base": [25.0, 75.0],
                         "treinos_semana": [2.5, 2.6], "dias_sem_treinar": [2.0, 1.0], "tempo_casa_meses": [1.0, 12.0],
                         "receita_por_assinante": [30.0, 26.0], "receita_liquida_mes": [3000.0, 7800.0],
                         "plano_anual_pct": [40.0, 50.0], "renovacao_desligada_pct": [4.0, 3.0],
                         "saida_jul_set_pct": [18.0, 13.0]})


RESUMO = {"teste": {"XGBoost": {"saida_observada": 0.10}},
          "por_segmento_teste": {"Recém-chegados": {"saída": 0.12, "auc_roc": 0.85, "assinantes": 80},
                                 "Ao ar livre": {"saída": 0.06, "auc_roc": 0.87, "assinantes": 280}},
          "aplicacao_30_09": {"Recém-chegados": {"score_medio": 0.15, "elegivel_acao": 60, "elegivel_oferta_paga": 30},
                              "Ao ar livre": {"score_medio": 0.09, "elegivel_acao": 150, "elegivel_oferta_paga": 20}}}


class PersonasTest(unittest.TestCase):
    def test_quadrante_compara_com_a_base(self):
        self.assertEqual(pe.quadrante(30, 0.12, 27, 0.10), "alto valor · alto risco")
        self.assertEqual(pe.quadrante(25, 0.06, 27, 0.10), "baixo valor · baixo risco")

    def test_tabela_do_slide2(self):
        motor = pd.DataFrame({"desafio": [45, 110], "plano_treino": [0, 3]}, index=["Recém-chegados", "Ao ar livre"])
        efeitos = pd.DataFrame({"segmento": ["Recém-chegados", "Recém-chegados"], "grupo": ["desafio", "cupom"],
                                "uplift": [0.045, 0.057]})
        t = pe.slide2(atual(), RESUMO, motor, efeitos).set_index("persona")
        self.assertEqual(list(t.index), ["Recém-chegados", "Ao ar livre"])            # ordem do slide
        self.assertEqual(t.loc["Recém-chegados", "quadrante"], "alto valor · alto risco")  # base: R$ 27 e 10%
        self.assertEqual(t.loc["Ao ar livre", "quadrante"], "baixo valor · baixo risco")
        self.assertEqual(t.loc["Recém-chegados", "campanha_mensal_cupom_reducao_pp"], 5.7)
        self.assertTrue(pd.isna(t.loc["Ao ar livre", "campanha_mensal_desafio_reducao_pp"]))

    def test_agregado_pondera_a_saida_pela_coorte_de_teste(self):
        tab = pd.DataFrame({"persona": ["A", "B"], "assinantes": [100, 300], "pct_base": [25.0, 75.0],
                            "receita_por_assinante": [30.0, 26.0]})
        resumo = {"teste": {"XGBoost": {"saida_observada": 0.10}},
                  "por_segmento_teste": {"A": {"saída": 0.20, "assinantes": 300}, "B": {"saída": 0.05, "assinantes": 100}}}
        linha = pe.agregar(tab, resumo, nomes=("A", "B"), rotulo="A + B", valor_base=27)
        self.assertAlmostEqual(linha["saida_60d_teste_pct"], round(100 * (0.20 * 300 + 0.05 * 100) / 400, 1))  # pesos de julho
        self.assertAlmostEqual(linha["receita_por_assinante"], (30 * 100 + 26 * 300) / 400)               # pesos de setembro
        self.assertEqual(linha["assinantes"], 400)

    def test_nao_acordar_conta_anuais_com_renovacao_desligada(self):
        lote = pd.DataFrame({"segmento": ["Adormecidos", "Adormecidos", "Ao ar livre", "Ao ar livre"],
                             "plano": ["anual", "anual", "mensal", "anual"],
                             "renovacao_desligada": [True, False, True, True]})
        na = pe.nao_acordar(lote)["nao_acordar"]
        self.assertEqual(na.to_dict(), {"Adormecidos": 1, "Ao ar livre": 1})     # o mensal desligado não entra

    def test_campanha_separa_pela_renovacao(self):
        # desligada: 4 de 4 saem no controle e 3 de 3 com contato; ligada: 0 de 2 e 1 de 2
        d = pd.DataFrame({"grupo": ["controle"] * 4 + ["conteudo", "cupom", "desafio"] + ["controle", "controle", "conteudo", "desafio"],
                          "churn": [True] * 7 + [False, False, True, False],
                          "renovacao_desligada": [True] * 7 + [False] * 4,
                          "segmento": ["Adormecidos"] * 11})
        t = pe.campanha_por_renovacao(d).set_index("recorte")
        self.assertEqual(t.loc["renovação já desligada", ["saidas_controle", "n_controle", "saidas_contato", "n_contato"]].tolist(),
                         [4, 4, 3, 3])
        self.assertEqual(t.loc["renovação ligada · Adormecidos", ["saida_controle_pct", "saida_contato_pct"]].tolist(), [0.0, 50.0])
        self.assertEqual(t.loc["renovação ligada", "contato"], "qualquer")

    def test_evolucao_junta_as_duas_versoes(self):
        ev = pe.evolucao(atual())
        self.assertEqual(ev["versao"].nunique(), 2)
        self.assertEqual(len(ev), len(pe.VERSAO_1) + 2)
        self.assertEqual(int(pe.VERSAO_1["assinantes"].sum()), 14753)


if __name__ == "__main__":
    unittest.main()
