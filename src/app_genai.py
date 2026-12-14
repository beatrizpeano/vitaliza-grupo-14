"""Redação opcional com Responses API. A decisão chega pronta do motor."""
import json
import os
import threading
import urllib.error
import urllib.request
from dataclasses import dataclass

from app_decisao import D, numero

URL = "https://api.openai.com/v1/responses"
ENTRADA_CENARIO = 400
MAX_SAIDA = 180
MENSAGENS = {
    "plano_treino": "Quer planejar sua próxima semana de treinos? Abra a Vitaliza e monte um plano que caiba na sua rotina.",
    "desafio": "Que tal retomar seu ritmo com duas metas de treino nesta semana? Abra a Vitaliza e escolha uma atividade que combine com a sua rotina.",
    "cupom": "Temos uma oferta para apoiar sua volta aos treinos: 30% de desconto por três meses no plano mensal. Confira as condições no app da Vitaliza.",
}


@dataclass(frozen=True)
class Precos:
    entrada_usd_milhao: D
    saida_usd_milhao: D
    cambio: D

    def valor(self, entrada, saida):
        return (D(entrada) * self.entrada_usd_milhao +
                D(saida) * self.saida_usd_milhao) * self.cambio / D(1000000)

    @property
    def estimativa(self):
        return self.valor(ENTRADA_CENARIO, MAX_SAIDA)


class Redator:
    simulado = False

    def __init__(self, chave="", modelo="", precos=None, limite=0, abrir=urllib.request.urlopen):
        self.chave, self.modelo, self.precos = chave, modelo, precos
        self.limite, self.abrir = limite, abrir
        self.chamadas = 0
        self.lock = threading.Lock()

    @classmethod
    def ambiente(cls):
        if os.getenv("VITALIZA_GENAI_SIMULADA") == "1":
            return RedatorSimulado()
        chave, modelo = os.getenv("OPENAI_API_KEY"), os.getenv("VITALIZA_OPENAI_MODEL")
        valores = [os.getenv(k) for k in (
            "VITALIZA_USD_INPUT_1M", "VITALIZA_USD_OUTPUT_1M", "VITALIZA_BRL_USD"
        )]
        if os.getenv("VITALIZA_HABILITAR_GENAI") != "1" or not chave or not modelo or not all(valores):
            return cls()
        precos = Precos(*(numero(v, minimo=D(".000001")) for v in valores))
        limite = int(numero(os.getenv("VITALIZA_MAX_CHAMADAS", "20"), maximo=D("1000")))
        return cls(chave, modelo, precos, limite)

    @property
    def habilitado(self):
        return bool(self.chave and self.modelo and self.precos and self.limite > 0)

    def mensagem(self, acao, segmento, usar_ia):
        if acao is None:
            return None
        base = {"texto": MENSAGENS[acao], "origem": "modelo de mensagem", "uso": None}
        if not usar_ia:
            return base
        if not self.habilitado:
            return {**base, "aviso": "GenAI indisponível neste ambiente."}
        with self.lock:
            if self.chamadas >= self.limite:
                return {**base, "aviso": "Limite de chamadas do servidor atingido."}
            self.chamadas += 1
        instrucao = (
            "Escreva uma única mensagem curta em português brasileiro para prévia no aplicativo Vitaliza. "
            "Reescreva o texto de referência sem inventar benefícios, valores, links ou condições. "
            "Preserve todas as condições de eventual desconto. Evite promessas e mantenha o tom respeitoso."
        )
        payload = {"model": self.modelo, "instructions": instrucao,
                   "input": f"Segmento: {segmento}. Referência: {base['texto']}",
                   "max_output_tokens": MAX_SAIDA, "store": False}
        req = urllib.request.Request(URL, data=json.dumps(payload).encode("utf-8"), method="POST",
                                     headers={"Authorization": f"Bearer {self.chave}", "Content-Type": "application/json"})
        try:
            with self.abrir(req, timeout=8) as resposta:
                data = json.load(resposta)
            if data.get("status") != "completed":
                raise ValueError("Resposta incompleta.")
            texto = " ".join(parte["text"].strip()
                            for item in data["output"] if item["type"] == "message"
                            for parte in item["content"] if parte["type"] == "output_text")
            if not texto:
                raise ValueError("Resposta vazia.")
            entrada, saida = data["usage"]["input_tokens"], data["usage"]["output_tokens"]
            return {"texto": texto, "origem": "GenAI · rascunho para conferência",
                    "uso": {"entrada": entrada, "saida": saida, "custo_brl": self.precos.valor(entrada, saida)}}
        except (OSError, urllib.error.URLError, ValueError, KeyError, TypeError):
            return {**base, "aviso": "A API não retornou uma mensagem utilizável. Confira o consumo no painel da API."}


class RedatorSimulado(Redator):
    """Demonstra a interface com exemplos locais, sem acesso à API."""
    simulado = True
    habilitado = True
    exemplos = {
        "desafio": "Bora criar um desafio de treino para esta semana? Escolha duas metas no app da Vitaliza e comece no seu ritmo.",
        "cupom": "Que tal retomar seus treinos com a Vitaliza? Confira no app a oferta de 30% de desconto por três meses no plano mensal e veja as condições.",
        "plano_treino": "Que tal organizar os próximos treinos? Abra a Vitaliza e monte um plano para a semana que combine com sua rotina.",
    }

    def __init__(self):
        super().__init__(precos=Precos(D("0"), D("0"), D("1")))

    def mensagem(self, acao, segmento, usar_ia):
        if acao is None or not usar_ia:
            return super().mensagem(acao, segmento, usar_ia)
        return {"texto": self.exemplos[acao], "origem": "GenAI simulada · exemplo local", "uso": None,
                "aviso": "Demonstração sem chamada à API. Nenhum token real foi medido."}
