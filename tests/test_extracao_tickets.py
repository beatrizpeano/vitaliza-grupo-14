"""Extração dos chamados com chamadas simuladas à API e dados sintéticos."""
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import extracao_tickets as ex


def tickets():
    linhas = [
        ("t1", "u1", "2026-09-20 10:00:00", "Cobraram duas vezes??", "cancelamento"),
        ("t2", "u1", "2026-09-29 10:00:00", "quero cancelar minha assinatura", "duvida_geral"),
        ("t3", "u2", "2026-06-01 10:00:00", "GPS parou de funcionar", "tecnico"),     # fora da janela de 30/09
        ("t4", "u2", "2026-10-01 09:00:00", "GPS parou de funcionar", "tecnico"),     # depois do corte
        ("t5", "u3", "2026-09-30 23:00:00", "cobraram  duas vezes??", "cobranca"),    # mesmo texto que t1
    ]
    t = pd.DataFrame(linhas, columns=["ticket_id", "user_id", "aberto_em", "texto_cliente", "categoria_atendente"])
    t["t"] = pd.to_datetime(t["aberto_em"])
    t["id_texto"] = t["texto_cliente"].map(ex.id_texto)
    return t


RESPOSTAS = {
    "cobraram duas vezes??": {"motivo": "cobranca", "intencao_cancelar": "nao", "tom": "negativo"},
    "quero cancelar minha assinatura": {"motivo": "cancelamento", "intencao_cancelar": "sim", "tom": "neutro"},
    "gps parou de funcionar": {"motivo": "tecnico", "intencao_cancelar": "nao", "tom": "negativo"},
}


class Falsa:
    """Simula o generateContent do Gemini: classifica pelos RESPOSTAS e informa tokens."""
    def __init__(self):
        self.chamadas = []

    def __call__(self, req, timeout=None):
        payload = json.loads(req.data)
        self.chamadas.append(payload)
        itens = json.loads(payload["contents"][0]["parts"][0]["text"])
        saida = [{"id": i["id"], **RESPOSTAS[i["texto"]]} for i in itens]
        corpo = {"candidates": [{"content": {"parts": [{"text": json.dumps(saida)}]}}],
                 "usageMetadata": {"promptTokenCount": 300, "candidatesTokenCount": 60}}
        return io.BytesIO(json.dumps(corpo).encode("utf-8"))


class ExtracaoTest(unittest.TestCase):
    def setUp(self):
        self.t = tickets()

    def test_textos_iguais_depois_de_normalizar_tem_o_mesmo_id(self):
        self.assertEqual(ex.id_texto("Cobraram duas vezes??"), ex.id_texto("cobraram  duas vezes?? "))
        self.assertEqual(len(ex.textos_distintos(self.t)), 3)

    def test_extrair_chama_uma_vez_por_texto_e_usa_o_cache(self):
        falsa = Falsa()
        with tempfile.TemporaryDirectory() as d:
            cache = Path(d) / "cache.csv"
            e = ex.extrair(self.t, "chave-de-teste", cache, abrir=falsa)
            ex.extrair(self.t, "chave-de-teste", cache, abrir=falsa)
        self.assertEqual(len(falsa.chamadas), 1)
        self.assertEqual(len(e), 3)
        self.assertAlmostEqual(e["tokens_entrada"].sum(), 300)
        self.assertIn("motivo:", falsa.chamadas[0]["systemInstruction"]["parts"][0]["text"])

    def test_limite_da_api_espera_e_tenta_de_novo(self):
        import urllib.error
        falsa, falhas = Falsa(), [1]

        def com_limite(req, timeout=None):
            if falhas:
                falhas.pop()
                raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {}, None)
            return falsa(req, timeout)

        e = ex.extrair(self.t, "x", Path(tempfile.mkdtemp()) / "c.csv", abrir=com_limite, espera=0)
        self.assertEqual(len(e), 3)
        self.assertEqual(len(falsa.chamadas), 1)

    def test_resposta_fora_do_esquema_e_recusada(self):
        with self.assertRaises(ValueError):
            ex.validar_resposta([{"id": "a", "motivo": "preco", "intencao_cancelar": "nao", "tom": "neutro"}], ["a"])
        with self.assertRaises(ValueError):
            ex.validar_resposta([{"id": "a", "motivo": "conta", "intencao_cancelar": "nao", "tom": "neutro"}], ["a", "b"])

    def test_acerto_so_conta_linhas_rotuladas(self):
        e = ex.extrair(self.t, "x", Path(tempfile.mkdtemp()) / "c.csv", abrir=Falsa())
        ids = ex.textos_distintos(self.t).set_index("texto")["id_texto"]
        rotulos = pd.DataFrame([
            {"id_texto": ids["cobraram duas vezes??"], "motivo": "cobranca", "intencao_cancelar": "nao", "tom": "neutro"},
            {"id_texto": ids["gps parou de funcionar"], "motivo": "tecnico", "intencao_cancelar": "nao", "tom": "negativo"},
            {"id_texto": ids["quero cancelar minha assinatura"], "motivo": "", "intencao_cancelar": "", "tom": ""},
        ])
        tab, _ = ex.acerto(rotulos, e)
        tab = tab.set_index("campo")
        self.assertEqual(tab.loc["motivo", "textos"], 2)
        self.assertEqual(tab.loc["motivo", "acerto"], 1.0)
        self.assertEqual(tab.loc["tom", "acerto"], 0.5)

    def test_planilha_lida_com_ponto_e_virgula_ou_virgula(self):
        r = ex.sortear_amostra(self.t, n=3)
        with tempfile.TemporaryDirectory() as d:
            for sep in (";", ","):
                p = Path(d) / "r.csv"
                r.to_csv(p, index=False, sep=sep, encoding="utf-8-sig")
                self.assertEqual(list(ex.ler_rotulos(p).columns), list(r.columns))
            p = Path(d) / "excel.csv"
            r.assign(id_texto="3,55E+116").to_csv(p, index=False, sep=";", encoding="utf-8-sig")
            self.assertEqual(sorted(ex.ler_rotulos(p)["id_texto"]), sorted(r["id_texto"]))   # id refeito pelo texto

    def test_variaveis_so_usam_chamados_da_janela_ate_o_corte(self):
        e = ex.extrair(self.t, "x", Path(tempfile.mkdtemp()) / "c.csv", abrir=Falsa())
        v = ex.variaveis_por_corte(self.t, e, "2026-09-30", ["u1", "u2", "u3"])
        self.assertEqual(v.loc["u1", "ia_cobranca_90d"], 1)
        self.assertTrue(v.loc["u1", "ia_intencao_cancelar_90d"])
        self.assertEqual(v.loc["u2", "ia_tecnico_90d"], 0)          # junho fica fora; outubro é depois do corte
        self.assertEqual(v.loc["u3", "ia_cobranca_90d"], 1)         # 23h do dia do corte entra
        self.assertEqual(v.loc["u1", "ia_tom_negativo_90d"], 1)

    def test_custo_e_concordancia(self):
        e = ex.extrair(self.t, "x", Path(tempfile.mkdtemp()) / "c.csv", abrir=Falsa())
        c = ex.custo(e, self.t, preco_entrada=0.10, preco_saida=0.40, cambio=5.0).iloc[0]
        self.assertAlmostEqual(c["custo_total_rs"], (300 * 0.10 + 60 * 0.40) / 1e6 * 5)
        self.assertEqual(c["assinantes_com_chamado"], 3)
        self.assertTrue(pd.isna(ex.custo(e, self.t).iloc[0]["custo_total_rs"]))
        k = ex.concordancia_atendente(self.t, e).iloc[0]
        self.assertEqual(k["chamados"], 4)                          # duvida_geral fica fora
        self.assertAlmostEqual(k["concordancia"], 0.75)             # t1: atendente disse cancelamento, texto é cobrança


if __name__ == "__main__":
    unittest.main()
