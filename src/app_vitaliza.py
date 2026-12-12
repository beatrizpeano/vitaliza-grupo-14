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

from app_decisao import CANAL, Cenario, D, carregar_evidencias, carregar_politica, decidir, numero
from app_genai import ENTRADA_CENARIO, MAX_SAIDA, Redator
from app_scores import perfis_locais

RAIZ = Path(__file__).resolve().parents[1]
WEB = Path(__file__).resolve().with_name("vitaliza_web")
ESTATICOS = {
    "/": ("index.html", "text/html"),
    "/app.css": ("app.css", "text/css"),
    "/app.js": ("app.js", "text/javascript"),
}


class Aplicacao:
    def __init__(self, perfis, diretorio_evidencia, redator, arquivo_politica=None):
        self.perfis = {p.codigo: p for p in perfis}
        self.politica = None
        if any(p.politica for p in self.perfis.values()):
            arquivo = arquivo_politica or RAIZ / "saidas" / "modelo" / "politica.json"
            self.politica = carregar_politica(arquivo, self.perfis.values())
        self.canais = self.politica.canais if self.politica else CANAL
        self.orcamento = self.politica.orcamento if self.politica else D("40000")
        self.volume_maximo = max(1800, len(self.perfis))
        self.ltv, self.efeitos = (
            (self.politica.ltv, self.politica.efeitos) if self.politica
            else carregar_evidencias(diretorio_evidencia)
        )
        self.redator = redator

    def catalogo(self):
        return {
            "perfis": [asdict(p) for p in self.perfis.values()],
            "genai": self.redator.habilitado,
            "politica_proposta": self.politica is not None,
            "canais": [{"codigo": k, "limite": limite, "nome": nome}
                       for k, (_, limite, nome) in self.canais.items()],
            "orcamento_maximo": self.orcamento, "volume_maximo": self.volume_maximo,
            "resgate_padrao_pct": self.politica.resgate * 100 if self.politica else None,
            "tokens": {"entrada": ENTRADA_CENARIO, "saida": MAX_SAIDA},
            "corte": "30/09/2026", "horizonte": "29/11/2026",
        }

    def avaliar(self, dados, gerar=False):
        if not isinstance(dados, dict):
            raise ValueError("Envie um objeto JSON.")
        perfil = self.perfis.get(dados.get("perfil", "")) if isinstance(dados.get("perfil"), str) else None
        canal = dados.get("canal")
        if perfil is None or not isinstance(canal, str) or canal not in self.canais:
            raise ValueError("Selecione um perfil e um canal válidos.")
        volume = inteiro(dados.get("volume", 1500), 1, self.volume_maximo)
        custo_canal, limite, _ = self.canais[canal]
        usados = 0 if limite is None else inteiro(dados.get("usados", 0), 0, limite)
        usar_ia = dados.get("genai") is True
        custo_ia = self.redator.precos.estimativa if usar_ia and self.redator.habilitado else D("0")
        resgate = dados.get("resgate")
        taxa = self.politica.resgate if self.politica else None
        if resgate is not None:
            taxa = numero(resgate, maximo=D("100")) / 100
        cenario = Cenario(canal, usados,
                          numero(dados.get("orcamento", self.orcamento), maximo=self.orcamento),
                          taxa, numero(dados.get("infra", 0), maximo=D("40000")), volume, custo_ia)
        decisao = decidir(perfil, cenario, self.ltv, self.efeitos, self.politica)
        mensagem = self.redator.mensagem(decisao["acao"], perfil.segmento, gerar and usar_ia)
        return {
            "decisao": decisao, "mensagem": mensagem,
            "custos": {"ia": custo_ia if self.redator.habilitado else None,
                       "ia_mes": custo_ia * volume if self.redator.habilitado else None,
                       "infra": cenario.infraestrutura_mes,
                       "infra_por_mensagem": cenario.infraestrutura_mes / volume,
                       "limite_canal": limite, "custo_canal": custo_canal},
        }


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
    args = parser.parse_args()
    try:
        app = Aplicacao(perfis_locais(os.getenv("VITALIZA_SCORES_FILE")),
                        RAIZ / "saidas" / "uplift", Redator.ambiente(), args.politica)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Não foi possível carregar os dados do app. {exc}\n")
    with servidor(app, args.port) as httpd:
        print(f"Vitaliza: http://127.0.0.1:{httpd.server_port}", flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
