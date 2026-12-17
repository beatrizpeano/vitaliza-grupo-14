"""O app roda o XGBoost salvo a cada consulta, sobre as variáveis do corte de cada código."""
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
import urllib.request
from unittest.mock import patch

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

import modelo_saida as ms
from app_genai import Redator
from app_inferencia import InferenciaXGB
from app_vitaliza import Aplicacao, servidor
import test_app_vitaliza as tav  # só o módulo: importar a classe repetiria os testes dela aqui

EVIDENCIA = tav.EVIDENCIA

COLUNAS = ["dias_sem_treinar", "treinos_semana", "renovacao_desligada"]


def modelo_sintetico(pasta):
    """XGBoost pequeno salvo como o notebook 04 salva, com pré-processamento de três colunas."""
    import xgboost as xgb
    rng = np.random.default_rng(0)
    X = pd.DataFrame(rng.uniform(0, 1, (200, 3)), columns=COLUNAS)
    y = (X["dias_sem_treinar"] + rng.normal(0, .2, 200) > .6).astype(int)
    modelo = xgb.XGBClassifier(n_estimators=20, max_depth=2, n_jobs=1, random_state=0).fit(X, y)
    prep = {"colunas_base": COLUNAS, "categoricas": [], "booleanas": [], "niveis": {}, "colunas": COLUNAS}
    ms.salvar(modelo, prep, {"nome": "teste"}, pasta)
    return modelo, X


class InferenciaTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.pasta = Path(tmp.name)
        self.modelo, X = modelo_sintetico(self.pasta)
        self.variaveis = X.head(5).set_axis([f"CASO-{i:05d}" for i in range(1, 6)]).rename_axis("codigo")
        self.arquivo = self.pasta / "app_variaveis.parquet"
        self.variaveis.to_parquet(self.arquivo)

    def test_score_e_o_do_modelo_salvo(self):
        inf = InferenciaXGB(self.arquivo, self.pasta)
        esperado = self.modelo.predict_proba(self.variaveis)[:, 1]
        for codigo, p in zip(self.variaveis.index, esperado):
            self.assertAlmostEqual(inf.score(codigo), float(p), places=6)

    def test_confere_com_o_lote_ate_o_arredondamento(self):
        inf = InferenciaXGB(self.arquivo, self.pasta)
        s = inf.score("CASO-00001")
        self.assertTrue(inf.conferir("CASO-00001", round(s, 6))["confere"])
        self.assertFalse(inf.conferir("CASO-00001", s + .01)["confere"])

    def test_colunas_fora_da_ordem_ou_codigo_desconhecido_falham(self):
        self.variaveis[COLUNAS[::-1]].to_parquet(self.arquivo)
        with self.assertRaisesRegex(ValueError, "colunas"):
            InferenciaXGB(self.arquivo, self.pasta)
        self.variaveis.to_parquet(self.arquivo)
        with self.assertRaisesRegex(ValueError, "sem variáveis"):
            InferenciaXGB(self.arquivo, self.pasta).score("CASO-99999")

    def test_variaveis_do_app_saem_por_codigo_sem_user_id(self):
        X = pd.DataFrame({"a": [1.0, np.nan, 3.0]}, index=["u1", "u2", "u3"])
        chave = pd.DataFrame({"codigo": ["CASO-00001", "CASO-00002", "CASO-00003"], "user_id": ["u3", "u1", "u2"]})
        v = ms.variaveis_app(X, chave)
        self.assertEqual(list(v.index), list(chave["codigo"]))
        self.assertEqual(v["a"].tolist()[:2], [3.0, 1.0])
        self.assertTrue(np.isnan(v["a"].iloc[2]))          # ausente continua ausente para o XGBoost
        self.assertNotIn("u1", " ".join(map(str, v.index)))


class AppInferenciaTest(unittest.TestCase):
    """O servidor devolve o score calculado agora junto com a decisão do lote."""
    setUp = tav.LoteOperacionalTest.setUp

    def test_consulta_traz_o_score_calculado_agora(self):
        modelo, prep, _ = ms.carregar()
        variaveis = pd.DataFrame(0.0, index=self.chave["codigo"], columns=prep["colunas"]).rename_axis("codigo")
        with tempfile.TemporaryDirectory() as tmp:
            arquivo = Path(tmp) / "app_variaveis.parquet"
            variaveis.to_parquet(arquivo)
            app = Aplicacao(self.perfis, EVIDENCIA, Redator(), self.politica, self.arquivo_decisao,
                            self.arquivo_chave, arquivo_variaveis=arquivo)
            esperado = float(modelo.predict_proba(variaveis.head(1))[0, 1])
            with servidor(app, 0) as http:
                thread = threading.Thread(target=http.serve_forever, daemon=True)
                thread.start()
                try:
                    url = f"http://127.0.0.1:{http.server_port}"
                    with urllib.request.urlopen(url + "/api/perfis", timeout=5) as resp:
                        self.assertTrue(json.loads(resp.read())["inferencia"])
                    respostas = {rota: self.consulta(url, rota, "CASO-00001") for rota in ("/api/avaliar", "/api/mensagem")}
                finally:
                    http.shutdown()
                    thread.join(timeout=5)
        for r in respostas.values():
            inf = r["inferencia"]
            self.assertAlmostEqual(inf["score"], esperado, places=6)
            self.assertFalse(inf["confere"])               # variáveis zeradas não reproduzem o score do lote
            self.assertIn("modelo_saida.py", inf["aviso"])
            self.assertIsNone(r["mensagem"])               # divergência bloqueia a mensagem
        self.assertTrue(respostas["/api/mensagem"]["decisao"]["acao"])   # o perfil teria ação e mensagem

    def test_score_que_confere_libera_a_mensagem(self):
        _, prep, _ = ms.carregar()
        variaveis = pd.DataFrame(0.0, index=self.chave["codigo"], columns=prep["colunas"]).rename_axis("codigo")
        with tempfile.TemporaryDirectory() as tmp:
            arquivo = Path(tmp) / "app_variaveis.parquet"
            variaveis.to_parquet(arquivo)
            app = Aplicacao(self.perfis, EVIDENCIA, Redator(), self.politica, self.arquivo_decisao,
                            self.arquivo_chave, arquivo_variaveis=arquivo)
        riscos = {p.codigo: float(p.risco) for p in self.perfis}
        with patch.object(app.inferencia, "score", side_effect=riscos.get):
            r = app.avaliar({"perfil": "CASO-00001"}, gerar=True)
        self.assertTrue(r["inferencia"]["confere"])
        self.assertIsNone(r["inferencia"]["aviso"])
        self.assertIsNotNone(r["mensagem"])

    @staticmethod
    def consulta(url, rota, codigo):
        req = urllib.request.Request(url + rota, data=json.dumps({"perfil": codigo}).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read())

    def test_variaveis_exigem_o_lote(self):
        with self.assertRaisesRegex(ValueError, "lote de decisões"):
            Aplicacao(self.perfis, EVIDENCIA, Redator(), self.politica, arquivo_variaveis="x.parquet")


if __name__ == "__main__":
    unittest.main()
