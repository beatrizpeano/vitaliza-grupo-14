"""Regras do motor de decisão com um lote sintético no formato de scores_corte_2026-09-30.parquet."""
from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import motor_decisao as md

POLITICA = {
    "efeito_central": {"cupom": 0.06, "desafio": 0.04}, "efeito_conservador": {"cupom": 0.034, "desafio": 0.013},
    "ltv": {"mensal": 246.62, "anual": 620.94}, "oferta": {"cupom": 35.91, "desafio": 0.0}, "resgate_padrao": 0.25,
    "custo_contato": 0.01,
}


def lote(n_mensal=3000, n_desligado=100, n_anual=400, semente=0):
    rng = np.random.default_rng(semente)
    score = rng.uniform(0, 1, n_mensal + n_desligado + n_anual)
    plano = ["mensal"] * (n_mensal + n_desligado) + ["anual"] * n_anual
    desligado = [False] * n_mensal + [True] * n_desligado + [False] * n_anual
    acao = [p == "mensal" and not x for p, x in zip(plano, desligado)]
    return pd.DataFrame({
        "user_id": [f"u{i:05d}" for i in range(len(score))], "plano": plano, "segmento": "Em casa",
        "score_churn": score, "renovacao_desligada": desligado, "elegivel_acao": acao,
        "elegivel_oferta_paga": [a and s >= 0.6 for a, s in zip(acao, score)], "motivo": "",
    })


class MotorTest(unittest.TestCase):
    def setUp(self):
        self.lote = lote()
        self.base = md.premissas(POLITICA, "central", 0.25)
        self.otimista = md.premissas(POLITICA, "central", 0.10)

    def test_sem_oferta_paga_para_anual_e_renovacao_desligada(self):
        d = md.alocar(self.lote, self.otimista)
        fora = d[d["plano"].eq("anual") | d["renovacao_desligada"]]
        self.assertFalse(fora["acao"].isin(["cupom", "desafio"]).any())
        self.assertTrue(d.loc[d["renovacao_desligada"], "acao"].eq("nao_contatar").all())

    def test_cupom_so_para_elegivel_a_oferta_paga(self):
        d = md.alocar(self.lote, self.otimista)
        self.assertTrue(d.loc[d["acao"].eq("cupom"), "elegivel_oferta_paga"].all())

    def test_orcamento_e_tetos(self):
        for p in (self.base, self.otimista):
            d = md.alocar(self.lote, p, orcamento=20000)
            self.assertLessEqual(d["reserva"].sum(), 20000 + 1e-6)
            self.assertLessEqual(d["canal"].eq("whatsapp").sum(), md.TETO["whatsapp"])
            self.assertLessEqual(d["canal"].eq("cs").sum(), md.TETO["cs"])

    def test_cupom_fica_com_maior_score_quando_falta_orcamento(self):
        d = md.alocar(self.lote, self.otimista, orcamento=10000)
        pagos = d[d["elegivel_oferta_paga"] & d["grupo"].isin(["tratamento", "piloto_canal"])]
        self.assertGreater(pagos["acao"].eq("cupom").sum(), 0)
        self.assertGreater(pagos["acao"].eq("desafio").sum(), 0)
        self.assertGreaterEqual(pagos.loc[pagos["acao"].eq("cupom"), "score_churn"].min(),
                                pagos.loc[pagos["acao"].eq("desafio"), "score_churn"].max())

    def test_controle_sorteado_sem_contato(self):
        d = md.alocar(self.lote, self.base)
        ctl = d[d["grupo"].eq("controle")]
        self.assertAlmostEqual(len(ctl), md.CONTROLE_MENSAL, delta=1)
        self.assertTrue(ctl["acao"].eq("nao_contatar").all())
        self.assertEqual(ctl["custo_esperado"].sum(), 0)

    def test_teste_do_anual_metade_e_metade(self):
        lt = self.lote.copy()
        anuais = lt.index[lt["plano"].eq("anual")]
        lt.loc[anuais[::2], "renovacao_desligada"] = True              # metade dos anuais já desligou a renovação
        d = md.alocar(lt, self.base)
        risco = d[d["plano"].eq("anual") & ~d["renovacao_desligada"] & d["score_churn"].ge(md.LIMIAR_TESTE_ANUAL)]
        self.assertEqual(set(risco["grupo"]), {"teste_anual", "controle_anual"})
        self.assertLessEqual(abs(risco["grupo"].eq("teste_anual").sum() - len(risco) / 2), 1)

    def test_motivo_fora_do_lote_para_anual_com_renovacao_desligada(self):
        cli = {"plano": "anual", "renovacao_desligada": True, "elegivel_acao": False, "elegivel_oferta_paga": False}
        r = md.recomendar({**cli, "user_id": "fora"}, self.base, saldo=100)
        self.assertEqual(r["acao"], "nao_contatar")
        self.assertTrue(r["motivo"].startswith("exclusão preventiva"))
        self.assertTrue(md.decidir_cliente({**cli, "renovacao_desligada": False}, self.base)["motivo"].startswith("anual:"))

    def test_nao_acordar_anual_com_renovacao_desligada(self):
        lt = self.lote.copy()
        anuais = lt.index[lt["plano"].eq("anual")]
        lt.loc[anuais[::2], "renovacao_desligada"] = True
        d = md.alocar(lt, self.base)
        na = d[d["plano"].eq("anual") & d["renovacao_desligada"]]
        self.assertEqual(set(na["grupo"]), {"nao_acordar"})
        self.assertTrue(na["acao"].eq("nao_contatar").all())
        self.assertEqual(na["custo_esperado"].sum(), 0)
        self.assertEqual(md.resumir(d, self.base)["nao_acordar"], len(na))

    def test_resgate_alto_prefere_desafio(self):
        cli = {"plano": "mensal", "renovacao_desligada": False, "elegivel_acao": True, "elegivel_oferta_paga": True}
        self.assertEqual(md.decidir_cliente(cli, self.base)["acao"], "desafio")
        self.assertEqual(md.decidir_cliente(cli, self.otimista)["acao"], "cupom")

    def test_cliente_e_lote_concordam_sem_aperto_de_orcamento(self):
        d = md.alocar(self.lote, self.base, n_controle=0)
        mensal = d[d["plano"].eq("mensal")]
        esperado = [md.decidir_cliente(c, self.base)["acao"] for c in mensal.to_dict("records")]
        self.assertEqual(mensal["acao"].tolist(), esperado)

    def test_saldo_apertado_troca_cupom_por_desafio(self):
        cli = {"plano": "mensal", "renovacao_desligada": False, "elegivel_acao": True, "elegivel_oferta_paga": True}
        r = md.decidir_cliente(cli, self.otimista, saldo=1.0)
        self.assertEqual(r["acao"], "desafio")
        self.assertAlmostEqual(r["reserva"], md.CANAIS["push_email"] + md.CUSTO_IA)
        self.assertEqual(md.decidir_cliente(cli, self.otimista, saldo=0.005)["acao"], "nao_contatar")

    def test_custo_de_ia_medido(self):
        # 182 tokens de entrada e 32 de saída a US$ 0,25 e 1,50 por milhão, câmbio de R$ 5,74
        self.assertAlmostEqual(md.CUSTO_IA, (182 * 0.25 + 32 * 1.50) / 1e6 * 5.74)
        self.assertLess(md.CUSTO_IA, 0.001)

    def test_paridade_com_saldo_apertado_sem_piloto(self):
        d = md.alocar(self.lote, self.otimista, orcamento=20000, n_controle=0)
        mensal = d[d["plano"].eq("mensal")]
        self.assertGreater(mensal["motivo"].eq("cupom sem orçamento: desafio").sum(), 0)
        for c in mensal.to_dict("records"):
            r = md.decidir_cliente(c, self.otimista, saldo=c["reserva"])
            self.assertEqual((r["acao"], r["canal"], r["motivo"]), (c["acao"], c["canal"], c["motivo"]))
            self.assertAlmostEqual(r["reserva"], c["reserva"])

    def test_recomendar_segue_o_lote_com_controle_e_piloto(self):
        d = md.alocar(self.lote, self.otimista, orcamento=20000, teto=md.TETO)
        for c in d.to_dict("records"):
            r = md.recomendar(c, self.otimista, decisao=d)
            self.assertEqual((r["grupo"], r["braco_canal"], r["acao"], r["canal"]), (c["grupo"], c["braco_canal"], c["acao"], c["canal"]))
        ctl = d[d["grupo"].eq("controle")].iloc[0].to_dict()
        self.assertEqual(md.recomendar(ctl, self.otimista, decisao=d)["acao"], "nao_contatar")

    def test_recomendar_fora_do_lote_usa_saldo(self):
        cli = {"user_id": "novo", "plano": "mensal", "renovacao_desligada": False, "elegivel_acao": True, "elegivel_oferta_paga": True}
        d = md.alocar(self.lote, self.otimista)
        r = md.recomendar(cli, self.otimista, decisao=d, saldo=1.0)
        self.assertEqual((r["origem"], r["grupo"], r["acao"]), ("avaliacao", "fora_do_lote", "desafio"))

    def test_piloto_marca_os_tres_bracos(self):
        d = md.alocar(lote(n_mensal=7000), self.base, teto=md.TETO)   # tratados suficientes para a piscina inteira
        piloto = d[d["grupo"].eq("piloto_canal")]
        self.assertEqual(len(piloto), 2 * sum(md.TETO.values()))
        self.assertEqual(piloto["braco_canal"].value_counts().to_dict(), {"push_email": 1800, "whatsapp": 1500, "cs": 300})
        self.assertTrue((piloto["braco_canal"] == piloto["canal"]).all())
        self.assertTrue(d.loc[~d["grupo"].eq("piloto_canal"), "braco_canal"].eq("").all())
        k = md.resumir(d, self.base)
        self.assertAlmostEqual(k["custo_piloto_canal"], 300 * 17.99 + 1500 * 0.39)
        self.assertAlmostEqual(k["valor_liquido_sem_piloto"] - k["valor_liquido"], k["custo_piloto_canal"])

    def test_piloto_de_canais_adiado_por_padrao(self):
        d = md.alocar(self.lote, self.base)
        self.assertFalse(d["grupo"].eq("piloto_canal").any())
        self.assertTrue(d.loc[d["acao"].ne("nao_contatar"), "canal"].eq("push_email").all())

    def test_controle_tem_poder_para_o_efeito_esperado(self):
        efeito = POLITICA["efeito_central"]["desafio"] * md.TRANSFERENCIA
        self.assertEqual(md.tamanho_amostra(md.SAIDA_CONTROLE, 0.0405 * 0.75), 1552)
        self.assertGreaterEqual(md.CONTROLE_MENSAL, md.tamanho_amostra(md.SAIDA_CONTROLE, efeito))

    def test_poder_com_bracos_desiguais(self):
        efeito = 0.0405 * 0.75
        n = md.tamanho_amostra(md.SAIDA_CONTROLE, efeito)
        self.assertAlmostEqual(md.poder(n, n, md.SAIDA_CONTROLE, efeito), 0.80, delta=0.01)
        # tratado maior que o controle só aumenta o poder; os dois braços acima do mínimo
        self.assertGreater(md.poder(4507, 1600, md.SAIDA_CONTROLE, efeito), md.poder(n, n, md.SAIDA_CONTROLE, efeito))
        self.assertEqual(md.poder(0, 1600, md.SAIDA_CONTROLE, efeito), 0.0)
        k = md.resumir(md.alocar(self.lote, self.base), self.base)
        self.assertIn("margem_incremental_estimada", k)
        self.assertNotIn("receita_preservada", k)
        self.assertTrue(0 <= k["poder_teste"] <= 1)

    def test_custo_de_contato_diferente_do_enunciado_falha(self):
        with self.assertRaises(ValueError):
            md.premissas({**POLITICA, "custo_contato": 0.40}, "central")

    def test_reprodutivel(self):
        a = md.alocar(self.lote, self.base)
        b = md.alocar(self.lote, self.base)
        pd.testing.assert_frame_equal(a, b)


if __name__ == "__main__":
    unittest.main()
