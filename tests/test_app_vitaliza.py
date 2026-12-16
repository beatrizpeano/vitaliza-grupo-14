from dataclasses import replace
import io
import os
import json
import tempfile
import threading
import unittest
from unittest.mock import patch
import urllib.error
import urllib.request
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from app_decisao import D, Cenario, carregar_evidencias, decidir
from app_genai import MODELO_GEMINI, URL_GEMINI, Precos, Redator, RedatorGemini, briefing
from app_scores import DEMO, perfis_demo_modelo, perfis_locais
from app_vitaliza import Aplicacao, servidor

EVIDENCIA = ROOT / "saidas" / "uplift"
PRECO = Precos(D("1"), D("2"), D("5"))


class MotorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ltv, cls.efeitos = carregar_evidencias(EVIDENCIA)

    def decisao(self, caso=0, **dados):
        return decidir(DEMO[caso], Cenario(**dados), self.ltv, self.efeitos)

    def test_evidencia_publicada(self):
        self.assertAlmostEqual(float(self.efeitos["mensal", "desafio"].uplift), .034569597, places=8)
        self.assertAlmostEqual(float(self.efeitos["mensal", "cupom"].uplift), .056396714, places=8)

    def test_contato_com_saldo_positivo_e_cupom_sem_resgate(self):
        r = self.decisao()
        self.assertEqual(r["acao"], "desafio")
        self.assertEqual([a["acao"] for a in r["opcoes"]], ["desafio"])
        self.assertEqual(r["custo"], D(".40"))
        self.assertGreater(r["conservador"], 0)

    def test_cupom_depende_do_cenario_de_resgate(self):
        self.assertEqual(self.decisao(resgate=D(".10"))["acao"], "cupom")
        self.assertEqual(self.decisao(resgate=D(".50"))["acao"], "desafio")

    def test_cupom_reserva_oferta_integral(self):
        resultado = self.decisao(resgate=D(".10"), orcamento=D("10"))
        cupom = next(opcao for opcao in resultado["opcoes"] if opcao["acao"] == "cupom")
        self.assertLess(cupom["custo"], D("10"))
        self.assertEqual(cupom["reserva"], D("36.31"))
        self.assertEqual(resultado["acao"], "desafio")

    def test_plano_inconclusivo_score_ausente_e_score_baixo(self):
        for caso in (1, 2, 3):
            with self.subTest(caso=caso):
                self.assertIsNone(self.decisao(caso=caso)["acao"])

    def test_limite_orcamento_infra_e_canal(self):
        for dados in ({"contatos_usados": 1500}, {"orcamento": D(".10")},
                      {"infraestrutura_mes": D("200")}, {"canal": "cs"}):
            with self.subTest(com=dados):
                self.assertIsNone(self.decisao(**dados)["acao"])

    def test_leitura_do_contrato_de_scores(self):
        dado = {"esquema": 1, "modelo": "XGBoost", "commit": "a" * 40,
                "corte": "2026-09-30", "horizonte_dias": 60,
                "perfis": [{"codigo": "CASO-01", "segmento": "Em casa",
                            "plano": "mensal", "score": .77, "limiar": .70}]}
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "perfis.json"
            f.write_text(json.dumps(dado), encoding="utf-8")
            self.assertEqual(perfis_locais(f)[0].risco, D(".77"))
            dado["horizonte_dias"] = 90
            f.write_text(json.dumps(dado), encoding="utf-8")
            with self.assertRaises(ValueError):
                perfis_locais(f)
            dado["horizonte_dias"] = 60
            dado["perfis"][0]["codigo"] = "nome@exemplo.com"
            f.write_text(json.dumps(dado), encoding="utf-8")
            with self.assertRaises(ValueError):
                perfis_locais(f)


class ContratoPoliticaTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        pasta = Path(tmp.name)
        self.arquivo = pasta / "perfis.json"
        self.politica = pasta / "politica.json"
        limiar = .17934171855449677
        self.perfis = {
            "esquema": 1, "modelo": "XGBoost", "commit": "a" * 40, "corte": "2026-09-30",
            "horizonte_dias": 60, "politica": "retencao_v1_proposta",
            "perfis": [
                self.perfil(1, "mensal", .647150, limiar, False, True, True),
                self.perfil(2, "mensal", .179342, limiar, False, True, False),
                self.perfil(3, "mensal", .998173, limiar, True, False, False),
                self.perfil(4, "anual", .993281, None, True, False, False),
            ],
        }
        # A visão do app pode arredondar para cima o score logo abaixo do corte.
        self.arquivo.write_text(json.dumps(self.perfis), encoding="utf-8")
        self.politica.write_text(json.dumps({
            "nome": self.perfis["politica"], "corte": self.perfis["corte"], "horizonte_dias": 60,
            "limiar": {"mensal": limiar, "anual": None},
            "resgate_padrao": .25, "custo_contato": .01, "orcamento_mensal": 40000,
            "oferta": {"cupom": 35.91, "desafio": 0},
            "efeito_conservador": {"cupom": .033599259784632005, "desafio": .012605453452165984},
            "efeito_central": {"cupom": .06022279940689947, "desafio": .04053985362539096},
            "ltv": {"mensal": 246.6222532723801, "anual": 620.9410897563658},
        }), encoding="utf-8")
        self.app = Aplicacao(perfis_locais(self.arquivo), EVIDENCIA, Redator(), self.politica)

    @staticmethod
    def perfil(n, plano, score, limiar, desligada, acao, paga):
        return {"codigo": f"CASO-{n:05d}", "plano": plano, "segmento": "Em casa",
                "score": score, "limiar": limiar, "renovacao_desligada": desligada,
                "elegivel_acao": acao, "elegivel_oferta_paga": paga}

    def avaliar_caso(self, n, **cenario):
        return self.app.avaliar({"perfil": f"CASO-{n:05d}", "canal": "push_email", **cenario})

    def test_quatro_casos_e_reserva_integral(self):
        for resgate, principal in ((10, "cupom"), (25, "desafio")):
            resultado = [self.avaliar_caso(n, resgate=resgate) for n in range(1, 5)]
            self.assertEqual([r["decisao"]["acao"] for r in resultado], [principal, "desafio", None, None])
            self.assertTrue(all(r["mensagem"] is None for r in resultado[2:]))
        cupom = self.avaliar_caso(1, resgate=10)["decisao"]
        self.assertAlmostEqual(cupom["custo"], 3.601)
        self.assertAlmostEqual(cupom["reserva"], 35.92)
        self.assertEqual(self.avaliar_caso(1, resgate=10, orcamento=35.91)["decisao"]["acao"], "desafio")
        self.assertEqual(self.avaliar_caso(1)["decisao"]["acao"], "desafio")
        self.assertIsNone(self.app.catalogo()["perfis"][-1]["limiar"])

    def test_rejeita_identificadores_e_politica_divergente(self):
        p = self.perfis["perfis"][0]
        p["user_id"] = "fixture"
        self.arquivo.write_text(json.dumps(self.perfis), encoding="utf-8")
        with self.assertRaises(ValueError):
            perfis_locais(self.arquivo)
        del p["user_id"]
        self.perfis["politica"] = "outra"
        self.arquivo.write_text(json.dumps(self.perfis), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "corresponder"):
            Aplicacao(perfis_locais(self.arquivo), EVIDENCIA, Redator(), self.politica)


class LoteOperacionalTest(unittest.TestCase):
    def setUp(self):
        import pandas as pd

        from motor_decisao import alocar, ler_politica, premissas

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        pasta = Path(tmp.name)
        self.politica = ROOT / "saidas" / "modelo" / "politica.json"
        politica = ler_politica(self.politica)
        lote = pd.DataFrame([
            {"user_id": f"local-{i}", "score_churn": .95 - i / 50,
             "plano": "mensal" if i < 8 else "anual", "segmento": "Em casa",
             "renovacao_desligada": False, "elegivel_acao": i < 8, "elegivel_oferta_paga": i < 5}
            for i in range(10)
        ])
        self.decisao = alocar(lote, premissas(politica, "central", .25), n_controle=2,
                              teto={"cs": 1, "whatsapp": 1})
        self.arquivo_decisao = pasta / "decisao.parquet"
        self.arquivo_chave = pasta / "chave.parquet"
        self.decisao.to_parquet(self.arquivo_decisao)
        self.chave = pd.DataFrame({
            "codigo": [f"CASO-{i + 1:05d}" for i in range(10)],
            "user_id": lote["user_id"],
        })
        self.chave.to_parquet(self.arquivo_chave)
        arquivo_perfis = pasta / "app_scores.json"
        perfis = []
        for codigo, r in zip(self.chave["codigo"], lote.itertuples()):
            perfil = ContratoPoliticaTest.perfil(
                0, r.plano, round(r.score_churn, 6), politica["limiar"][r.plano],
                r.renovacao_desligada, r.elegivel_acao, r.elegivel_oferta_paga)
            perfis.append({**perfil, "codigo": codigo})
        arquivo_perfis.write_text(json.dumps({
            "esquema": 1, "modelo": "XGBoost", "commit": "a" * 40, "corte": politica["corte"],
            "horizonte_dias": 60, "politica": politica["nome"], "perfis": perfis,
        }), encoding="utf-8")
        self.perfis = perfis_locais(arquivo_perfis)

    def abrir_app(self, **arquivos):
        return Aplicacao(self.perfis, EVIDENCIA, Redator(), self.politica,
                         arquivos.get("decisao", self.arquivo_decisao),
                         arquivos.get("chave", self.arquivo_chave))

    def test_http_respeita_decisao_do_lote_sem_revelar_identificadores(self):
        app = self.abrir_app()
        with servidor(app, 0) as http:
            thread = threading.Thread(target=http.serve_forever, daemon=True)
            thread.start()
            try:
                url = f"http://127.0.0.1:{http.server_port}"
                with urllib.request.urlopen(url + "/api/perfis", timeout=5) as resp:
                    catalogo = resp.read().decode()
                    self.assertTrue(json.loads(catalogo)["lote_operacional"])
                    self.assertNotIn("local-", catalogo)
                for c in self.chave.itertuples():
                    req = urllib.request.Request(url + "/api/mensagem",
                        data=json.dumps({"perfil": c.codigo, "orcamento": 0, "resgate": 100}).encode(),
                        headers={"Content-Type": "application/json"})
                    with urllib.request.urlopen(req, timeout=5) as resp:
                        corpo = resp.read().decode()
                    resposta = json.loads(corpo)
                    d = resposta["decisao"]
                    original = self.decisao[self.decisao["user_id"].eq(c.user_id)].iloc[0]
                    self.assertEqual(d["origem"], "lote")
                    self.assertEqual(d["grupo"], original.grupo)
                    self.assertEqual(d["braco_canal"], original.braco_canal)
                    self.assertEqual(d["acao"], None if original.acao == "nao_contatar" else original.acao)
                    self.assertAlmostEqual(d["custo"], original.custo_esperado)
                    self.assertAlmostEqual(d["reserva"], original.reserva)
                    self.assertNotIn(c.user_id, corpo)
                    if original.grupo in {"controle", "controle_anual"}:
                        self.assertIsNone(resposta["mensagem"])
                    if original.grupo == "teste_anual":
                        self.assertIsNotNone(resposta["mensagem"])
                        self.assertIsNone(d["valor"])
                        self.assertIsNone(d["uplift"])
            finally:
                http.shutdown()
                thread.join(timeout=5)

    def test_lote_incompleto_ou_trocado_falha_antes_da_primeira_consulta(self):
        with self.assertRaisesRegex(ValueError, "juntos"):
            self.abrir_app(chave=None)
        self.chave.iloc[:-1].to_parquet(self.arquivo_chave)
        with self.assertRaisesRegex(ValueError, "mesmo lote"):
            self.abrir_app()
        self.chave.assign(user_id=self.chave["user_id"].iloc[::-1].to_numpy()).to_parquet(self.arquivo_chave)
        with self.assertRaisesRegex(ValueError, "ordem de exportação"):
            self.abrir_app()


class RedatorTest(unittest.TestCase):
    def test_genai_simulada_mostra_exemplo_sem_chave_e_sem_rede(self):
        with patch.dict(os.environ, {"VITALIZA_GENAI_SIMULADA": "1"}, clear=True):
            redator = Redator.ambiente()
        with patch.object(redator, "abrir", side_effect=AssertionError("Rede inesperada")) as abrir:
            app = Aplicacao(DEMO, EVIDENCIA, redator)
            self.assertTrue(app.catalogo()["genai_simulada"])
            cenario = {"perfil": "DEMO-01", "canal": "whatsapp", "genai": True, "resgate": 10}
            resposta = app.avaliar(cenario, gerar=True)
            mensagem = resposta["mensagem"]
            self.assertEqual(resposta["decisao"]["acao"], "cupom")
            self.assertEqual(resposta["custos"]["ia"], 0)
            self.assertIsNone(mensagem["uso"])
            self.assertIn("GenAI simulada", mensagem["origem"])
            self.assertIn("30% de desconto por três meses no plano mensal", mensagem["texto"])
            self.assertNotEqual(mensagem["texto"], app.avaliar(cenario)["mensagem"]["texto"])
            self.assertIsNone(app.avaliar({**cenario, "perfil": "DEMO-02"}, gerar=True)["mensagem"])
            abrir.assert_not_called()

    def test_briefing_muda_e_resposta_com_oferta_inventada_cai_na_referencia(self):
        entradas = []

        def fake(req, timeout):
            entradas.append(json.loads(json.loads(req.data)["input"]))
            return io.BytesIO(json.dumps({
                "status": "completed",
                "output": [{"type": "message", "content": [
                    {"type": "output_text", "text": "Ganhe 50% de desconto por três meses no plano mensal."}
                ]}],
                "usage": {"input_tokens": 60, "output_tokens": 10},
            }).encode())

        gen = Redator("fake", "simulado", PRECO, 3, fake)
        p1 = DEMO[0]
        p2 = replace(p1, codigo="DEMO-05", segmento="Em casa", risco=D(".45"), limiar=D(".30"))
        app = Aplicacao([p1, p2], EVIDENCIA, gen)
        for perfil in (p1, p2):
            dados = {"perfil": perfil.codigo, "canal": "whatsapp", "genai": True, "resgate": 10}
            msg = app.avaliar(dados, gerar=True)["mensagem"]
            self.assertEqual(msg["origem"], "modelo de mensagem")
            self.assertIn("30% de desconto por três meses no plano mensal", msg["texto"])
            self.assertIsNotNone(msg["uso"])
        self.assertNotEqual(entradas[0]["briefing"], entradas[1]["briefing"])
        self.assertEqual([e["briefing"]["faixa de risco"] for e in entradas], ["alto", "médio"])
        for entrada in entradas:
            self.assertNotIn("DEMO-", json.dumps(entrada))
            self.assertNotIn("0.78", json.dumps(entrada))

    def test_configuracao_local_e_precedencia_da_simulacao(self):
        with tempfile.TemporaryDirectory() as tmp:
            arq = Path(tmp) / ".env"
            arq.write_text("GITHUB_TOKEN=ignorar\nVITALIZA_HABILITAR_GENAI=1\n"
                           "OPENAI_API_KEY='teste'\nVITALIZA_OPENAI_MODEL=exemplo\n"
                           "VITALIZA_USD_INPUT_1M=1\nVITALIZA_USD_OUTPUT_1M=2\nVITALIZA_BRL_USD=5\n",
                           encoding="utf-8")
            with patch.dict(os.environ, {}, clear=True):
                self.assertTrue(Redator.ambiente(arq).habilitado)
            with patch.dict(os.environ, {"VITALIZA_GENAI_SIMULADA": "1"}, clear=True):
                redator = Redator.ambiente(arq)
                self.assertTrue(redator.simulado)
                self.assertEqual(redator.chave, "")

    def test_resposta_e_custo_medidos_sem_api_real(self):
        def fake(req, timeout):
            payload = json.loads(req.data)
            self.assertEqual(timeout, 8)
            self.assertIs(payload["store"], False)
            self.assertEqual(payload["max_output_tokens"], 180)
            self.assertNotIn("DEMO-01", payload["input"])
            return io.BytesIO(json.dumps({
                "status": "completed",
                "output": [{"type": "message", "content": [
                    {"type": "output_text", "text": "Que tal escolher um treino hoje?"}]}],
                "usage": {"input_tokens": 60, "output_tokens": 10},
            }).encode())
        gen = Redator("fake", "simulado", PRECO, 1, fake)
        resultado = gen.mensagem("desafio", "Em casa", True)
        self.assertEqual(resultado["uso"]["custo_brl"], D(".0004"))
        self.assertIn("Limite", gen.mensagem("desafio", "Em casa", True)["aviso"])
        self.assertEqual(gen.chamadas, 1)

    def test_gemini_demo_da_politica_projeta_custo_e_preserva_cupom(self):
        politica = ROOT / "saidas" / "modelo" / "politica.json"
        perfis = perfis_demo_modelo(json.loads(politica.read_text(encoding="utf-8")))
        config = {"GEMINI_API_KEY": "chave-de-teste", "VITALIZA_HABILITAR_GENAI": "1",
                  "VITALIZA_GENAI_PROVEDOR": "gemini", "VITALIZA_USD_INPUT_1M": ".25",
                  "VITALIZA_USD_OUTPUT_1M": "1.50", "VITALIZA_BRL_USD": "5.50"}
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, config, clear=True):
            gen = Redator.ambiente(Path(tmp) / ".env")
        app = Aplicacao(perfis, EVIDENCIA, gen, politica, demo_modelo=True)
        with patch.object(gen, "_solicitar", return_value=(
                "Confira 30% de desconto por três meses no plano mensal.", 182, 32)) as chamada:
            r = app.avaliar({"perfil": "DEMO-M01", "canal": "push_email",
                             "genai": True, "resgate": 10}, gerar=True)
        self.assertEqual(r["decisao"]["acao"], "cupom")
        self.assertEqual(r["mensagem"]["uso"]["custo_brl"], D("0"))
        self.assertEqual(r["mensagem"]["uso"]["custo_projetado_brl"], D(".00051425"))
        contexto = json.loads(chamada.call_args.args[1])["briefing"]
        self.assertEqual(contexto["score fictício"], .65)
        self.assertEqual(contexto["faixa de risco"], "alto")
        self.assertNotIn("DEMO-", json.dumps(contexto))
        perfil = replace(perfis[0], risco=D(".179342"), elegivel_oferta_paga=False)
        self.assertEqual(briefing(perfil, {"acao": "desafio"})["faixa de risco"], "abaixo do terço alto")

    def test_gemini_usa_perfil_ficticio_e_mede_tokens(self):
        def fake(req, timeout):
            self.assertEqual(req.full_url, URL_GEMINI)
            self.assertEqual(req.get_header("X-goog-api-key"), "chave-de-teste")
            entrada = json.loads(req.data)["contents"][0]["parts"][0]["text"]
            self.assertEqual(json.loads(entrada)["briefing"]["segmento"], "Esporádicos")
            self.assertNotIn("DEMO-01", entrada)
            return io.BytesIO(json.dumps({
                "candidates": [{"finishReason": "STOP", "content": {"parts": [
                    {"thought": True, "text": "oculto"},
                    {"text": "Confira 30% de desconto por três meses no plano mensal."},
                ]}}],
                "usageMetadata": {"promptTokenCount": 85, "candidatesTokenCount": 13, "thoughtsTokenCount": 4},
            }).encode("utf-8"))

        config = {"GEMINI_API_KEY": "chave-de-teste", "VITALIZA_HABILITAR_GENAI": "1",
                  "VITALIZA_GENAI_PROVEDOR": "gemini"}
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, config, clear=True):
            redator = Redator.ambiente(Path(tmp) / ".env")
        self.assertIsInstance(redator, RedatorGemini)
        cenario = {"perfil": "DEMO-01", "canal": "whatsapp", "genai": True, "resgate": 10}
        with patch.object(redator, "abrir", side_effect=fake) as abrir:
            app = Aplicacao(DEMO, EVIDENCIA, redator)
            resposta = app.avaliar(cenario, gerar=True)["mensagem"]
            abrir.assert_called_once()
        self.assertIn(MODELO_GEMINI, resposta["origem"])
        self.assertNotIn("oculto", resposta["texto"])
        self.assertEqual(resposta["uso"], {"entrada": 85, "saida": 17, "custo_brl": D("0")})

        with patch.object(redator, "abrir", side_effect=AssertionError("Rede inesperada")) as abrir:
            app = Aplicacao([replace(DEMO[0], codigo="CASO-01")], EVIDENCIA, redator)
            self.assertTrue(app.catalogo()["genai_simulada"])
            resposta = app.avaliar({**cenario, "perfil": "CASO-01"}, gerar=True)["mensagem"]
            self.assertIsNone(resposta["uso"])
            abrir.assert_not_called()

    def test_timeout_e_acao_ausente(self):
        def falha(*a, **kw):
            raise TimeoutError
        gen = Redator("fake", "simulado", PRECO, 1, falha)
        self.assertIsNone(gen.mensagem(None, "Em casa", True))
        self.assertEqual(gen.chamadas, 0)
        r = gen.mensagem("desafio", "Em casa", True)
        self.assertEqual(r["origem"], "modelo de mensagem")
        self.assertIsNone(r["uso"])
        self.assertIn("não retornou", r["aviso"])


class HttpTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app = Aplicacao(DEMO, EVIDENCIA, Redator())
        cls.http = servidor(app, 0)
        cls.url = "http://127.0.0.1:" + str(cls.http.server_port)
        cls.thread = threading.Thread(target=cls.http.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.http.server_close()
        cls.thread.join(timeout=3)

    def api(self, path, dados=None, **headers):
        req = urllib.request.Request(self.url + path,
            data=None if dados is None else json.dumps(dados).encode(),
            headers={"Content-Type": "application/json", **headers})
        return urllib.request.urlopen(req, timeout=5)

    def test_tela_catalogo_e_fluxo_sugerido(self):
        with self.api("/") as resp:
            self.assertIn("Decisão de retenção", resp.read().decode())
        with self.api("/app.js") as resp:
            self.assertIn("javascript", resp.headers["Content-Type"])
        with self.api("/api/perfis") as resp:
            self.assertEqual(len(json.load(resp)["perfis"]), 4)
        with self.api("/api/avaliar", {"perfil": "DEMO-01", "canal": "whatsapp"}) as resp:
            d = json.load(resp)
            self.assertEqual(d["decisao"]["acao"], "desafio")
            self.assertEqual(d["mensagem"]["origem"], "modelo de mensagem")

    def test_sem_evidencia_e_sem_api(self):
        with self.api("/api/mensagem", {"perfil": "DEMO-02", "canal": "whatsapp", "genai": True}) as resp:
            d = json.load(resp)
            self.assertIsNone(d["decisao"]["acao"])
            self.assertIsNone(d["mensagem"])
        with self.api("/api/mensagem", {"perfil": "DEMO-01", "canal": "whatsapp", "genai": True}) as resp:
            self.assertIn("indisponível", json.load(resp)["mensagem"]["aviso"])

    def test_comparacao_expoe_premissas_e_bloqueios(self):
        mensal = {"perfil": "DEMO-01", "canal": "whatsapp"}
        with self.api("/api/avaliar", mensal) as resp:
            d = json.load(resp)["decisao"]
            desafio, cupom = d["comparacao"]
            self.assertEqual(desafio["acao"], "desafio")
            self.assertIn("taxa de resgate", cupom["situacao"])
            self.assertNotIn("custo", cupom)
        with self.api("/api/avaliar", {**mensal, "resgate": 10}) as resp:
            d = json.load(resp)["decisao"]
            self.assertEqual(d["acao"], "cupom")
            self.assertAlmostEqual(d["comparacao"][1]["custo"], 3.991)
        with self.api("/api/avaliar", {**mensal, "orcamento": .10}) as resp:
            d = json.load(resp)["decisao"]
            self.assertIsNone(d["acao"])
            self.assertIn("orçamento restante", d["motivo"])
        with self.api("/api/avaliar", {**mensal, "perfil": "DEMO-02"}) as resp:
            d = json.load(resp)["decisao"]
            self.assertEqual(len(d["comparacao"]), 2)
            self.assertTrue(all("Evidência insuficiente" in a["situacao"] for a in d["comparacao"]))

    def test_validacao_e_origem_externa(self):
        dados = {"perfil": "DEMO-01", "canal": "whatsapp", "volume": 0}
        with self.assertRaises(urllib.error.HTTPError) as bad:
            self.api("/api/avaliar", dados)
        self.assertEqual(bad.exception.code, 400)
        with self.assertRaises(urllib.error.HTTPError) as forbidden:
            self.api("/api/avaliar", dados, Origin="https://outro.example")
        self.assertEqual(forbidden.exception.code, 403)


if __name__ == "__main__":
    unittest.main()
