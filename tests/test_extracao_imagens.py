"""Mapas de calor: medidas de pixel e leitura com a API simulada, em imagens sintéticas."""
import base64
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
import pandas as pd
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import extracao_imagens as ei

BEGE, RUA, PARQUE, AVENIDA = (236, 233, 226), (252, 252, 250), (197, 226, 175), (250, 236, 190)
AMARELO, LARANJA = (254, 235, 126), (252, 138, 81)


def mapa(trechos=(), cor=LARANJA):
    """Fundo com rua, parque e avenida; cada trecho é uma linha horizontal (linha, coluna inicial, comprimento)."""
    a = np.zeros((40, 40, 3), dtype=np.uint8) + np.array(BEGE, dtype=np.uint8)
    a[5, :], a[:, 30] = RUA, AVENIDA
    a[20:30, 20:28] = PARQUE
    for lin, col, n in trechos:
        a[lin, col:col + n] = cor
    return a


class Falsa:
    def __init__(self, resposta=None):
        self.chamadas, self.resposta = [], resposta

    def __call__(self, req, timeout=None):
        payload = json.loads(req.data)
        self.chamadas.append(payload)
        n = sum(1 for p in payload["contents"][0]["parts"] if "inline_data" in p)
        itens = self.resposta or [{"id": f"imagem {k + 1}", "variedade_rotas": "uma", "repeticao": "alta",
                                   "ambiente": "ruas"} for k in range(n)]
        corpo = {"candidates": [{"content": {"parts": [{"text": json.dumps(itens)}]}}],
                 "usageMetadata": {"promptTokenCount": 1000 * n, "candidatesTokenCount": 40 * n}}
        return io.BytesIO(json.dumps(corpo).encode("utf-8"))


class ImagensTest(unittest.TestCase):
    def test_fundo_nao_conta_como_rota(self):
        m = ei.medidas(mapa())
        self.assertEqual((m["rota_pct"], m["trechos"]), (0.0, 0))

    def test_medidas_da_rota(self):
        m = ei.medidas(mapa([(10, 2, 10), (35, 2, 10)]))
        self.assertEqual(m["trechos"], 2)
        self.assertAlmostEqual(m["rota_pct"], 20 / 1600)
        self.assertGreater(m["calor_medio"], 0.6)                   # laranja
        self.assertLess(ei.medidas(mapa([(10, 2, 10)], cor=AMARELO))["calor_medio"], 0.05)
        self.assertEqual(ei.medidas(mapa([(10, 2, 2)]))["trechos"], 0)   # mancha menor que TRECHO_MINIMO

    def test_id_devolvido_com_texto_e_normalizado(self):
        r = ei.validar_resposta([{"id": "imagem 2", "variedade_rotas": "uma", "repeticao": "baixa", "ambiente": "ruas"},
                                 {"id": "1", "variedade_rotas": "muitas", "repeticao": "alta", "ambiente": "misto"}],
                                ["1", "2"])
        self.assertEqual(sorted(r["id"]), ["1", "2"])
        with self.assertRaises(ValueError):
            ei.validar_resposta([{"id": "1", "variedade_rotas": "varias", "repeticao": "alta", "ambiente": "ruas"}], ["1"])

    def test_nome_do_arquivo_nao_vai_para_a_api(self):
        with tempfile.TemporaryDirectory() as d:
            arq = Path(d) / "u_segredo123.png"
            Image.fromarray(mapa([(10, 2, 10)])).save(arq)
            falsa = Falsa()
            campos, tokens = ei.classificar([arq], "chave-de-teste", abrir=falsa)
        enviado = json.dumps(falsa.chamadas)
        self.assertNotIn("u_segredo123", enviado)
        self.assertEqual(list(campos["id"]), ["1"])
        self.assertEqual(tokens["entrada"], 1000)
        partes = falsa.chamadas[0]["contents"][0]["parts"]
        imagem = Image.open(io.BytesIO(base64.b64decode(next(p for p in partes if "inline_data" in p)["inline_data"]["data"])))
        self.assertEqual(imagem.size, (384, 384))

    def test_categorias_pixel_por_tercis(self):
        px = pd.DataFrame({"trechos": [1, 2, 5, 0, 3, 4], "calor_medio": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6]})
        c = ei.categorias_pixel(px)
        self.assertEqual(list(c["variedade_rotas"]), ["uma", "poucas", "muitas", "uma", "poucas", "muitas"])
        self.assertEqual(c["repeticao"].value_counts().to_dict(), {"baixa": 2, "media": 2, "alta": 2})

    def test_acerto_so_conta_mapas_rotulados(self):
        e = pd.DataFrame({"codigo": ["IMG-001", "IMG-002"], "variedade_rotas": ["uma", "muitas"],
                          "repeticao": ["alta", "baixa"], "ambiente": ["ruas", "parque"]})
        r = pd.DataFrame({"codigo": ["IMG-001", "IMG-002"], "variedade_rotas": ["uma", ""],
                          "repeticao": ["media", ""], "ambiente": ["ruas", ""]})
        tab = ei.acerto(r, e).set_index("campo")
        self.assertEqual(tab.loc["variedade_rotas", "mapas"], 1)
        self.assertEqual(tab.loc["repeticao", "acerto"], 0.0)

    def test_acerto_ia_e_pixels_contra_os_mesmos_rotulos(self):
        px = pd.DataFrame({"user_id": ["u1", "u2", "u3"], "data": ei.DATAS[0], "trechos": [1, 5, 2],
                           "calor_medio": [0.1, 0.5, 0.7]})
        amostra = pd.DataFrame({"codigo": ["IMG-001", "IMG-002", "IMG-003"], "user_id": ["u1", "u2", "u3"]})
        e = pd.DataFrame({"codigo": ["IMG-001", "IMG-002", "IMG-003"], "variedade_rotas": ["uma", "poucas", "poucas"],
                          "repeticao": ["baixa", "media", "alta"], "ambiente": ["ruas", "misto", "parque"]})
        r = pd.DataFrame({"codigo": ["IMG-001", "IMG-002", "IMG-003"], "variedade_rotas": ["uma", "muitas", "poucas"],
                          "repeticao": ["baixa", "media", "alta"], "ambiente": ["ruas", "misto", "misto"]})
        t = ei.acerto_ia_x_pixels(r, e, amostra, px).set_index("campo")
        self.assertAlmostEqual(t.loc["variedade_rotas", "acerto_ia"], 2 / 3)
        self.assertEqual(t.loc["variedade_rotas", "acerto_pixels"], 1.0)     # 1, 5 e 2 trechos
        self.assertTrue(pd.isna(t.loc["ambiente", "acerto_pixels"]))
        inf, sup = ei.ic_wilson(23, 30)
        self.assertAlmostEqual(inf, 0.590, places=2)
        self.assertAlmostEqual(sup, 0.882, places=2)
        self.assertEqual((t.loc["variedade_rotas", "so_ia_acerta"], t.loc["variedade_rotas", "so_pixels_acertam"]), (0, 1))

    def test_mcnemar_exato(self):
        self.assertAlmostEqual(ei.mcnemar_exato(8, 2), 0.109375)          # 2 × P(X ≤ 2), X ~ Bin(10; 0,5)
        self.assertEqual(ei.mcnemar_exato(0, 0), 1.0)

    def test_concordancia_entre_rotuladores(self):
        a = pd.DataFrame({"codigo": ["IMG-001", "IMG-002", "IMG-003"], "variedade_rotas": ["uma", "poucas", "muitas"],
                          "repeticao": ["baixa", "media", "alta"], "ambiente": ["ruas", "misto", "parque"]})
        b = pd.DataFrame({"codigo": ["IMG-001", "IMG-002", "IMG-003"], "variedade_rotas": ["Uma ", "poucas", ""],
                          "repeticao": ["Baixa", "alta", "alta"], "ambiente": ["ruas", "misto", "parque"]})
        k = ei.concordancia_rotuladores(a, b).set_index("campo")
        self.assertEqual(k.loc["repeticao", "mapas"], 2)                    # IMG-003 incompleto na segunda
        self.assertEqual(k.loc["variedade_rotas", "concordancia"], 1.0)     # caixa e espaços não contam
        self.assertEqual(k.loc["repeticao", "concordancia"], 0.5)
        c = ei.concordancia_rotuladores(a.assign(repeticao="media"), b.assign(repeticao="Média")).set_index("campo")
        self.assertEqual(c.loc["repeticao", "concordancia"], 1.0)           # acento não conta

    def test_custo_por_mapa(self):
        e = pd.DataFrame({"chamada": [1, 1], "tokens_entrada": [1000.0, 1000.0], "tokens_saida": [40.0, 40.0]})
        c = ei.custo(e, 10, 0.25, 1.50, 5.74).iloc[0]
        self.assertAlmostEqual(c["custo_projetado_por_mapa_rs"], (1000 * 0.25 + 40 * 1.50) / 1e6 * 5.74)
        self.assertAlmostEqual(c["custo_projetado_todos_os_mapas_rs"], c["custo_projetado_por_mapa_rs"] * 10)
        self.assertEqual(c["custo_cobrado_rs"], 0.0)


if __name__ == "__main__":
    unittest.main()
