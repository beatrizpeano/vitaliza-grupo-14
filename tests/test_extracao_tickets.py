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

    def test_dado_pessoal_nao_chega_ao_pedido_externo(self):
        t = tickets()
        t.loc[0, "texto_cliente"] = ("Cobraram duas vezes?? fala com maria.silva@exemplo.com, 11 98765-4321, "
                                    "cpf 123.456.789-09, pedido 99887766, veja https://exemplo.com/x")
        t["id_texto"] = t["texto_cliente"].map(ex.id_texto)
        falsa = Falsa()
        RESPOSTAS[ex.normalizar(ex.mascarar(ex.normalizar(t.loc[0, "texto_cliente"])))] = RESPOSTAS["cobraram duas vezes??"]
        ex.extrair(t, "x", Path(tempfile.mkdtemp()) / "c.csv", abrir=falsa)
        enviado = json.dumps(falsa.chamadas)
        for dado in ["maria.silva@exemplo.com", "98765-4321", "123.456.789-09", "99887766", "https://exemplo.com"]:
            self.assertNotIn(dado, enviado)
        for marcador in ["[email]", "[telefone]", "[documento]", "[numero]", "[link]"]:
            self.assertIn(marcador, enviado)
        self.assertNotIn(t.loc[0, "id_texto"], enviado)              # o hash do texto não vai para a API

    def test_varredura_conta_dados_pessoais(self):
        t = tickets()
        t.loc[0, "texto_cliente"] = "meu email é a@b.com"
        v = ex.varredura_privacidade(t).set_index("tipo")["textos"]
        self.assertEqual(v["email"], 1)
        self.assertEqual(v["telefone"], 0)

    def test_matrizes_comparam_ia_e_atendente_com_os_mesmos_rotulos(self):
        e = ex.extrair(self.t, "x", Path(tempfile.mkdtemp()) / "c.csv", abrir=Falsa())
        ids = ex.textos_distintos(self.t).set_index("texto")["id_texto"]
        rotulos = pd.DataFrame([
            {"id_texto": ids["cobraram duas vezes??"], "motivo": "cobranca", "intencao_cancelar": "nao", "tom": "negativo"},
            {"id_texto": ids["gps parou de funcionar"], "motivo": "tecnico", "intencao_cancelar": "nao", "tom": "negativo"},
        ])
        confusao, dist, acerto_at = ex.matrizes(self.t, e, rotulos)
        self.assertEqual(set(confusao["fonte"]), {"ia", "atendente"})
        ia = confusao[(confusao["fonte"] == "ia") & (confusao["campo"] == "motivo")]
        self.assertEqual(int(ia["textos"].sum()), 2)
        self.assertIn("IA (301 textos)", set(dist["fonte"]))
        self.assertTrue(0 <= acerto_at["todos"] <= acerto_at["fora_duvida_geral"] <= 1)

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
        self.assertEqual(tab.loc["tom", "classe_majoritaria"], 0.5)       # um neutro e um negativo à mão
        self.assertEqual(tab.loc["motivo", "kappa"], 1.0)

    def test_acerto_por_classe_mostra_a_classe_fraca(self):
        confusao = pd.DataFrame({"fonte": ["ia", "ia", "ia", "atendente"], "campo": "motivo",
                                 "rotulo_mao": ["cancelamento", "cancelamento", "cobranca", "cancelamento"],
                                 "classificado": ["cancelamento", "cobranca", "cobranca", "cancelamento"],
                                 "textos": [5, 6, 17, 11]})
        t = ex.acerto_por_classe(confusao).set_index(["fonte", "rotulo_mao"])
        self.assertEqual(t.loc[("ia", "cancelamento"), ["textos", "acertos"]].tolist(), [11, 5])
        self.assertEqual(t.loc[("ia", "cobranca"), "acerto"], 1.0)
        self.assertEqual(t.loc[("atendente", "cancelamento"), "acerto"], 1.0)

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

    def test_segunda_rotulagem_sem_rotulos_nem_ia(self):
        r = pd.DataFrame({"id_texto": [f"t{k}" for k in range(5)], "texto": [f"texto {k}" for k in range(5)],
                          "motivo": ["conta", "conta", "", "tecnico", "cobranca"], "intencao_cancelar": ["nao"] * 5,
                          "tom": ["neutro"] * 5})
        s = ex.segunda_amostra(r, n=3)
        self.assertEqual(len(s), 3)
        self.assertNotIn("t2", set(s["id_texto"]))                          # só textos com os três rótulos
        self.assertTrue(s[ex.CAMPOS].eq("").all().all())                    # sem os rótulos da primeira rotulagem

    def test_concordancia_e_kappa_entre_rotuladores(self):
        um = pd.DataFrame({"id_texto": ["a", "b", "c", "d"], "motivo": ["conta", "cobranca", "conta", "tecnico"],
                           "intencao_cancelar": ["nao", "sim", "nao", "nao"], "tom": ["neutro"] * 4})
        dois = um.copy()
        dois.loc[3, "motivo"] = "conta"
        k = ex.concordancia_rotuladores(um, dois).set_index("campo")
        self.assertEqual(k.loc["motivo", "textos"], 4)
        self.assertAlmostEqual(k.loc["motivo", "concordancia"], 0.75)
        self.assertAlmostEqual(k.loc["intencao_cancelar", "kappa"], 1.0)
        self.assertTrue(pd.isna(k.loc["tom", "kappa"]))                     # uma classe só: kappa indefinido

    def test_custo_e_concordancia(self):
        e = ex.extrair(self.t, "x", Path(tempfile.mkdtemp()) / "c.csv", abrir=Falsa())
        c = ex.custo(e, self.t, preco_entrada=0.10, preco_saida=0.40, cambio=5.0).iloc[0]
        self.assertAlmostEqual(c["custo_projetado_rs"], (300 * 0.10 + 60 * 0.40) / 1e6 * 5)
        self.assertEqual(c["assinantes_com_chamado"], 3)
        self.assertTrue(pd.isna(ex.custo(e, self.t).iloc[0]["custo_projetado_rs"]))
        k = ex.concordancia_atendente(self.t, e).iloc[0]
        self.assertEqual(k["chamados"], 4)                          # duvida_geral fica fora
        self.assertAlmostEqual(k["concordancia"], 0.75)             # t1: atendente disse cancelamento, texto é cobrança


if __name__ == "__main__":
    unittest.main()
