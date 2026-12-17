"""Servidor local da demonstração. Execute com python src/app_vitaliza.py."""
import argparse
import json
import os
from dataclasses import asdict
from decimal import Decimal
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from app_decisao import CANAL, Cenario, D, carregar_evidencias, decidir, numero
from app_genai import ENTRADA_CENARIO, MAX_SAIDA, Redator, RedatorSimulado, briefing
from app_scores import DEMO, perfis_demo_modelo, perfis_locais

RAIZ = Path(__file__).resolve().parents[1]
WEB = Path(__file__).resolve().with_name("vitaliza_web")
ESTATICOS = {
    "/": ("index.html", "text/html"),
    "/app.css": ("app.css", "text/css"),
    "/app.js": ("app.js", "text/javascript"),
}


class Aplicacao:
    def __init__(self, perfis, diretorio_evidencia, redator, arquivo_politica=None,
                 arquivo_decisao=None, arquivo_chave=None, demo_modelo=False, arquivo_variaveis=None):
        self.perfis = {p.codigo: p for p in perfis}
        self.motor = None
        if any(p.politica for p in self.perfis.values()):
            from app_motor import MotorApp
            arquivo = arquivo_politica or RAIZ / "saidas" / "modelo" / "politica.json"
            self.motor = MotorApp(arquivo, self.perfis.values(), arquivo_decisao, arquivo_chave)
            self.canais = {"push_email": (D(str(self.motor.premissas.canais["push_email"])), None, "Push e e-mail")}
        else:
            if arquivo_decisao or arquivo_chave:
                raise ValueError("O lote de decisões exige a visão pseudonimizada atual do modelo.")
            self.canais = CANAL
            self.ltv, self.efeitos = carregar_evidencias(diretorio_evidencia)
        self.orcamento = self.motor.orcamento if self.motor else D("40000")
        self.volume_maximo = max(1800, len(self.perfis))
        self.demo_modelo = bool(demo_modelo and self.motor and not self.motor.operacional
                                and tuple(self.perfis.values()) == perfis_demo_modelo(self.motor.politica))
        self.inferencia = None
        if arquivo_variaveis:
            if not (self.motor and self.motor.operacional):
                raise ValueError("As variáveis do modelo acompanham o lote de decisões (--decisao e --chave).")
            from app_inferencia import InferenciaXGB
            self.inferencia = InferenciaXGB(arquivo_variaveis)
        if redator.somente_demo and not self.demo_modelo and any(p not in DEMO for p in self.perfis.values()):
            redator = RedatorSimulado()
        self.redator = redator

    def catalogo(self):
        return {
            "perfis": [asdict(p) for p in self.perfis.values()],
            "genai": self.redator.habilitado,
            "genai_simulada": self.redator.simulado,
            "motor_compartilhado": self.motor is not None,
            "lote_operacional": bool(self.motor and self.motor.operacional),
            "inferencia": self.inferencia is not None,
            "perfil_inicial": self.motor.perfil_inicial if self.motor else None,
            "canais": [{"codigo": k, "limite": limite, "nome": nome}
                       for k, (_, limite, nome) in self.canais.items()],
            "orcamento_maximo": self.orcamento, "volume_maximo": self.volume_maximo,
            "resgate_padrao_pct": self.motor.resgate * 100 if self.motor else None,
            "tokens": {"entrada": ENTRADA_CENARIO, "saida": MAX_SAIDA},
            "corte": "30/09/2026", "horizonte": "29/11/2026",
        }

    def avaliar(self, dados, gerar=False):
        if not isinstance(dados, dict):
            raise ValueError("Envie um objeto JSON.")
        perfil = self.perfis.get(dados.get("perfil", "")) if isinstance(dados.get("perfil"), str) else None
        if perfil is None:
            raise ValueError("Selecione um perfil válido.")
        usar_ia = dados.get("genai") is True
        if self.motor and self.motor.operacional:
            decisao = self.motor.avaliar(perfil, saldo=None, resgate=None, custo_adicional=None)
            inferencia = self.inferencia.conferir(perfil.codigo, perfil.risco) if self.inferencia else None
            # score divergente: lote e modelo não são da mesma exportação; nenhuma mensagem sai dessa decisão
            bloqueada = inferencia is not None and not inferencia["confere"]
            return {"decisao": decisao, "custos": None, "inferencia": inferencia,
                    "mensagem": None if bloqueada else self.mensagem(perfil, decisao, gerar and usar_ia)}
        canal = dados.get("canal")
        if not isinstance(canal, str) or canal not in self.canais:
            raise ValueError("Selecione um perfil e um canal válidos.")
        volume = inteiro(dados.get("volume", 1500), 1, self.volume_maximo)
        custo_canal, limite, _ = self.canais[canal]
        usados = 0 if limite is None else inteiro(dados.get("usados", 0), 0, limite)
        custo_ia = self.redator.precos.estimativa if usar_ia and self.redator.habilitado else D("0")
        resgate = dados.get("resgate")
        taxa = self.motor.resgate if self.motor else None
        if resgate is not None:
            taxa = numero(resgate, maximo=D("100")) / 100
        cenario = Cenario(canal, usados,
                          numero(dados.get("orcamento", self.orcamento), maximo=self.orcamento),
                          taxa, numero(dados.get("infra", 0), maximo=D("40000")), volume, custo_ia)
        if self.motor:
            decisao = self.motor.avaliar(perfil, cenario.orcamento, cenario.resgate,
                                         custo_ia + cenario.infraestrutura_mes / volume)
        else:
            decisao = decidir(perfil, cenario, self.ltv, self.efeitos)
        mensagem = self.mensagem(perfil, decisao, gerar and usar_ia)
        return {
            "decisao": decisao, "mensagem": mensagem,
            "custos": {"ia": custo_ia if self.redator.habilitado else None,
                       "ia_mes": custo_ia * volume if self.redator.habilitado else None,
                       "infra": cenario.infraestrutura_mes,
                       "infra_por_mensagem": cenario.infraestrutura_mes / volume,
                       "limite_canal": limite, "custo_canal": custo_canal},
        }

    def mensagem(self, perfil, decisao, gerar):
        contexto = None
        if gerar and decisao["acao"]:
            dias = self.motor.dias_renovacao.get(perfil.codigo) if self.motor else None
            contexto = briefing(perfil, decisao, dias)
            if self.demo_modelo:
                contexto["score fictício"] = float(perfil.risco)
        return self.redator.mensagem(decisao["acao"], perfil.segmento, gerar, contexto)


def inteiro(v, minimo, maximo):
    n = numero(v, D(minimo), D(maximo))
    if n != n.to_integral_value():
        raise ValueError("Use números inteiros para volumes e contatos.")
    return int(n)


class Handler(BaseHTTPRequestHandler):
    def responde(self, status, tipo, conteudo):
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(conteudo)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(conteudo)

    def json(self, status, dados):
        def decimal(obj):
            if isinstance(obj, Decimal):
                return float(obj)
            raise TypeError(type(obj).__name__)
        conteudo = json.dumps(dados, ensure_ascii=False, default=decimal, allow_nan=False).encode("utf-8")
        self.responde(status, "application/json; charset=utf-8", conteudo)

    def origem_local(self):
        host = self.headers.get("Host", "")
        permitidos = {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
        origin = self.headers.get("Origin")
        return host in permitidos and (not origin or origin == f"http://{host}")

    def do_GET(self):
        if not self.origem_local():
            self.json(HTTPStatus.FORBIDDEN, {"erro": "Abra o endereço local do servidor."})
            return
        rota = urlsplit(self.path).path
        if rota == "/api/perfis":
            self.json(HTTPStatus.OK, self.server.app.catalogo())
        elif rota in ESTATICOS:
            arquivo, tipo = ESTATICOS[rota]
            self.responde(HTTPStatus.OK, tipo + "; charset=utf-8", (WEB / arquivo).read_bytes())
        else:
            self.json(HTTPStatus.NOT_FOUND, {"erro": "Página indisponível."})

    def do_POST(self):
        if not self.origem_local():
            self.json(HTTPStatus.FORBIDDEN, {"erro": "Requisição de fora do aplicativo local."})
            return
        rota = urlsplit(self.path).path
        if rota not in {"/api/avaliar", "/api/mensagem"}:
            self.json(HTTPStatus.NOT_FOUND, {"erro": "Operação inexistente."})
            return
        if self.headers.get_content_type() != "application/json":
            self.json(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"erro": "Use application/json."})
            return
        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
            if not 0 < tamanho <= 4096:
                raise ValueError("Tamanho da requisição inválido.")
            dados = json.loads(self.rfile.read(tamanho))
            self.json(HTTPStatus.OK, self.server.app.avaliar(dados, gerar=rota == "/api/mensagem"))
        except (ValueError, UnicodeError):
            self.json(HTTPStatus.BAD_REQUEST, {"erro": "Confira o perfil e os valores do cenário."})


def servidor(aplicacao, porta):
    httpd = ThreadingHTTPServer(("127.0.0.1", porta), Handler)
    httpd.app = aplicacao
    return httpd


def main():
    parser = argparse.ArgumentParser(description="Demonstração local da Vitaliza")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--politica", type=Path, help="Arquivo de política produzido pelo notebook 04")
    parser.add_argument("--decisao", type=Path, help="Parquet de decisões produzidas pelo motor")
    parser.add_argument("--chave", type=Path, help="Parquet local que relaciona os códigos do app")
    parser.add_argument("--variaveis", type=Path,
                        help="Parquet local com as variáveis do modelo por código; o app roda o XGBoost salvo a cada consulta")
    parser.add_argument("--demo-modelo", action="store_true",
                        help="Demonstração com perfis fictícios e a política oficial")
    args = parser.parse_args()
    try:
        arquivo_scores = os.getenv("VITALIZA_SCORES_FILE")
        politica = args.politica or RAIZ / "saidas" / "modelo" / "politica.json"
        if args.demo_modelo:
            if arquivo_scores or args.decisao or args.chave:
                raise ValueError("Use --demo-modelo sem arquivos do lote ou VITALIZA_SCORES_FILE.")
            from motor_decisao import ler_politica
            perfis = perfis_demo_modelo(ler_politica(politica))
        else:
            perfis = perfis_locais(arquivo_scores)
        app = Aplicacao(perfis, RAIZ / "saidas" / "uplift", Redator.ambiente(),
                        politica, args.decisao, args.chave, demo_modelo=args.demo_modelo,
                        arquivo_variaveis=args.variaveis)
    except (OSError, ValueError, ImportError, KeyError, TypeError) as exc:
        parser.exit(2, f"Não foi possível carregar os dados do app. {exc}\n")
    with servidor(app, args.port) as httpd:
        print(f"Vitaliza: http://127.0.0.1:{httpd.server_port}", flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
