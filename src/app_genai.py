"""Redação opcional com GenAI. A decisão chega pronta do motor."""
import json
import os
import re
import threading
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from app_decisao import D, numero

URL = "https://api.openai.com/v1/responses"
MODELO_GEMINI = "gemini-3.1-flash-lite"
URL_GEMINI = f"https://generativelanguage.googleapis.com/v1beta/models/{MODELO_GEMINI}:generateContent"
ENTRADA_CENARIO = 400
MAX_SAIDA = 180
MENSAGENS = {
    "plano_treino": "Quer planejar sua próxima semana de treinos? Abra a Vitaliza e monte um plano que caiba na sua rotina.",
    "desafio": "Que tal retomar seu ritmo com duas metas de treino nesta semana? Abra a Vitaliza e escolha uma atividade que combine com a sua rotina.",
    "cupom": "Temos uma oferta para apoiar sua volta aos treinos: 30% de desconto por três meses no plano mensal. Confira as condições no app da Vitaliza.",
}


DESCRICOES = {
    "Ao ar livre": "prefere atividades ao ar livre",
    "Em casa": "costuma treinar em casa",
    "Esporádicos": "treina com pouca regularidade",
    "Adormecidos": "está há algum tempo sem treinar",
    "Recém-chegados": "está começando a usar a Vitaliza",
}
CONVITES = {
    "Ao ar livre": "Que tal reservar um tempo para treinar ao ar livre?",
    "Em casa": "Que tal encaixar um treino em casa na sua rotina?",
    "Esporádicos": "Que tal escolher um dia da semana para se movimentar?",
    "Adormecidos": "Que tal retomar o ritmo com uma atividade leve?",
    "Recém-chegados": "Que tal explorar a Vitaliza e escolher um treino para começar?",
}
OPCOES_AMBIENTE = (
    "VITALIZA_GENAI_SIMULADA", "VITALIZA_HABILITAR_GENAI", "OPENAI_API_KEY",
    "VITALIZA_OPENAI_MODEL", "VITALIZA_USD_INPUT_1M", "VITALIZA_USD_OUTPUT_1M",
    "VITALIZA_BRL_USD", "VITALIZA_MAX_CHAMADAS", "VITALIZA_GENAI_PROVEDOR", "GEMINI_API_KEY",
)
ARQUIVO_AMBIENTE = Path(__file__).resolve().parents[1] / ".env"
VALORES = re.compile(r"R\$|\d+(?:[.,]\d+)*(?:\s*%)?", re.IGNORECASE)
PRAZO_CUPOM = re.compile(r"\b(?:três|3)\s+meses\b", re.IGNORECASE)


def _configuracao(arquivo):
    valores = {}
    if arquivo.is_file():
        for linha in arquivo.read_text(encoding="utf-8-sig").splitlines():
            nome, sep, valor = linha.partition("=")
            nome, valor = nome.strip(), valor.strip()
            if sep and nome in OPCOES_AMBIENTE:
                if len(valor) >= 2 and valor[0] in {"'", '"'} and valor[0] == valor[-1]:
                    valor = valor[1:-1]
                valores[nome] = valor
    return {nome: os.environ.get(nome, valores.get(nome)) for nome in OPCOES_AMBIENTE}


def briefing(perfil, decisao, dias=None):
    risco = perfil.risco
    if risco is None:
        faixa = "indisponível"
    elif perfil.politica and perfil.plano == "mensal":
        # A elegibilidade preserva a comparação original antes do arredondamento do score.
        faixa = "alto" if perfil.elegivel_oferta_paga else "abaixo do terço alto"
    else:
        faixa = "alto" if risco >= D(".50") else "médio" if risco >= D(".20") else "baixo"
    grupo = decisao.get("grupo")
    contexto = {
        "segmento": perfil.segmento, "descrição": DESCRICOES[perfil.segmento],
        "plano": perfil.plano, "faixa de risco": faixa, "ação": decisao["acao"],
        "motivo": {
            "teste_anual": "oferta de plano de treino em teste anual",
            "piloto_canal": "ação selecionada para piloto experimental de canal",
        }.get(grupo, "ação elegível conforme a política e o orçamento aplicados"),
    }
    braco = decisao.get("braco_canal")
    if braco in {"push_email", "whatsapp", "cs"}:
        contexto["braço do piloto"] = braco
    if isinstance(dias, int) and 0 <= dias <= 400:
        contexto["dias até renovação"] = dias
    return contexto


def _texto_valido(texto, acao):
    numeros = lambda s: {re.sub(r"\s", "", m) for m in VALORES.findall(s)}
    if not texto or re.search(r"https?://|www\.|\b(?:score|churn|faixa de risco|risco de saída)\b",
                              texto, re.IGNORECASE):
        return False
    if numeros(texto) - numeros(MENSAGENS[acao]) - ({"3"} if acao == "cupom" else set()):
        return False
    if acao == "cupom":
        return "30%" in numeros(texto) and bool(PRAZO_CUPOM.search(texto)) and "plano mensal" in texto.lower()
    return True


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
    somente_demo = False
    origem = "GenAI · rascunho para conferência"

    def __init__(self, chave="", modelo="", precos=None, limite=0, abrir=urllib.request.urlopen,
                 precos_producao=None):
        self.chave, self.modelo, self.precos = chave, modelo, precos
        self.precos_producao = precos_producao
        self.limite, self.abrir = limite, abrir
        self.chamadas = 0
        self.lock = threading.Lock()

    @classmethod
    def ambiente(cls, arquivo=ARQUIVO_AMBIENTE):
        config = _configuracao(arquivo)
        if config["VITALIZA_GENAI_SIMULADA"] == "1":
            return RedatorSimulado()
        if config["VITALIZA_HABILITAR_GENAI"] != "1":
            return cls()
        provedor = config["VITALIZA_GENAI_PROVEDOR"] or "openai"
        if provedor not in {"gemini", "openai"}:
            raise ValueError("Selecione gemini ou openai como provedor de GenAI.")
        limite = int(numero(config["VITALIZA_MAX_CHAMADAS"] or "20", maximo=D("1000")))
        valores = [config[k] for k in (
            "VITALIZA_USD_INPUT_1M", "VITALIZA_USD_OUTPUT_1M", "VITALIZA_BRL_USD"
        )]
        if provedor == "gemini":
            chave = config["GEMINI_API_KEY"]
            if not chave:
                return cls()
            if any(valores) and not all(valores):
                raise ValueError("Preencha as duas tarifas da API e o câmbio para projetar o custo do Gemini.")
            projecao = Precos(*(numero(v, minimo=D(".000001")) for v in valores)) if all(valores) else None
            return RedatorGemini(chave, MODELO_GEMINI, Precos(D("0"), D("0"), D("1")), limite,
                                 precos_producao=projecao)
        chave, modelo = config["OPENAI_API_KEY"], config["VITALIZA_OPENAI_MODEL"]
        if not chave or not modelo or not all(valores):
            return cls()
        precos = Precos(*(numero(v, minimo=D(".000001")) for v in valores))
        return cls(chave, modelo, precos, limite)

    @property
    def habilitado(self):
        return bool(self.chave and self.modelo and self.precos and self.limite > 0)

    def mensagem(self, acao, segmento, usar_ia, contexto=None):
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
            "Preserve todas as condições de eventual desconto. Evite promessas e mantenha o tom respeitoso. "
            "Use o briefing para adaptar o exemplo, sem citar score, faixa de risco ou motivo interno ao cliente."
        )
        entrada_prompt = json.dumps({"briefing": contexto or {"segmento": segmento},
                                     "referência": base["texto"]}, ensure_ascii=False)
        try:
            texto, entrada, saida = self._solicitar(instrucao, entrada_prompt)
            if any(type(tokens) is not int or tokens < 0 for tokens in (entrada, saida)):
                raise ValueError("Contagem de tokens inválida.")
            uso = {"entrada": entrada, "saida": saida, "custo_brl": self.precos.valor(entrada, saida)}
            if self.precos_producao:
                uso["custo_projetado_brl"] = self.precos_producao.valor(entrada, saida)
            if not _texto_valido(texto, acao):
                return {**base, "uso": uso, "briefing": contexto,
                        "aviso": "Rascunho fora da referência. Foi usada a mensagem de referência."}
            return {"texto": texto, "origem": self.origem, "uso": uso, "briefing": contexto}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return {**base, "aviso": "A API não retornou uma mensagem utilizável. Confira o consumo no painel da API."}

    def _post(self, url, payload, headers):
        req = urllib.request.Request(
            url, data=json.dumps(payload).encode("utf-8"), method="POST",
            headers={**headers, "Content-Type": "application/json"},
        )
        with self.abrir(req, timeout=8) as resposta:
            return json.load(resposta)

    def _solicitar(self, instrucao, entrada):
        payload = {"model": self.modelo, "instructions": instrucao, "input": entrada,
                   "max_output_tokens": MAX_SAIDA, "store": False}
        data = self._post(URL, payload, {"Authorization": f"Bearer {self.chave}"})
        if data.get("status") != "completed":
            raise ValueError("Resposta incompleta.")
        texto = " ".join(parte["text"].strip()
                        for item in data["output"] if item["type"] == "message"
                        for parte in item["content"] if parte["type"] == "output_text")
        return texto, data["usage"]["input_tokens"], data["usage"]["output_tokens"]


class RedatorGemini(Redator):
    somente_demo = True
    origem = f"Gemini · {MODELO_GEMINI} · rascunho para conferência"

    def _solicitar(self, instrucao, entrada):
        payload = {
            "systemInstruction": {"parts": [{"text": instrucao}]},
            "contents": [{"role": "user", "parts": [{"text": entrada}]}],
            "generationConfig": {"maxOutputTokens": MAX_SAIDA,
                                 "thinkingConfig": {"thinkingLevel": "MINIMAL"}},
        }
        data = self._post(URL_GEMINI, payload, {"x-goog-api-key": self.chave})
        alternativas = data.get("candidates") or []
        if not alternativas or alternativas[0].get("finishReason") != "STOP":
            raise ValueError("Resposta incompleta.")
        texto = " ".join(parte["text"].strip() for parte in alternativas[0]["content"]["parts"]
                        if "text" in parte and not parte.get("thought"))
        uso = data["usageMetadata"]
        return texto, uso["promptTokenCount"], uso["candidatesTokenCount"] + uso.get("thoughtsTokenCount", 0)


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

    def mensagem(self, acao, segmento, usar_ia, contexto=None):
        if acao is None or not usar_ia:
            return super().mensagem(acao, segmento, usar_ia)
        texto = " ".join(filter(None, (CONVITES.get(segmento), self.exemplos[acao])))
        return {"texto": texto, "origem": "GenAI simulada · exemplo local", "uso": None,
                "briefing": contexto,
                "aviso": "Demonstração sem chamada à API. Nenhum token real foi medido."}
