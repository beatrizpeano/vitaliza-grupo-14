"""Motor da demonstração. O risco seleciona; o experimento estima o efeito."""
import csv
import json
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

D = Decimal
ZERO = D("0")
ONE = D("1")
CANAL = {
    "whatsapp": (D("0.40"), 1500, "WhatsApp"),
    "cs": (D("18.00"), 300, "Atendimento de CS"),
}
ACOES = {
    "desafio": ("Desafio de treino", ZERO),
    "cupom": ("Cupom mensal", D("35.91")),
}
SEGMENTOS = {"Ao ar livre", "Em casa", "Esporádicos", "Adormecidos", "Recém-chegados"}


def numero(valor, minimo=ZERO, maximo=None):
    try:
        n = D(str(valor))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError("Número inválido.") from exc
    if not n.is_finite() or n < minimo or (maximo is not None and n > maximo):
        raise ValueError("Valor fora dos limites.")
    return n


@dataclass(frozen=True)
class Perfil:
    codigo: str
    segmento: str
    plano: str
    risco: Decimal | None
    limiar: Decimal | None
    origem: str
    politica: str | None = None
    renovacao_desligada: bool | None = None
    elegivel_acao: bool | None = None
    elegivel_oferta_paga: bool | None = None


@dataclass(frozen=True)
class Cenario:
    canal: str = "whatsapp"
    contatos_usados: int = 0
    orcamento: Decimal = D("40000")
    resgate: Decimal | None = None
    infraestrutura_mes: Decimal = ZERO
    mensagens_mes: int = 1500
    custo_ia: Decimal = ZERO


@dataclass(frozen=True)
class Evidencia:
    uplift: Decimal
    limite_inferior: Decimal


def carregar_evidencias(diretorio):
    with (diretorio / "ltv_por_plano.csv").open(encoding="utf-8", newline="") as f:
        ltv = {r["plano"]: numero(r["ltv_margem"]) for r in csv.DictReader(f)}
    efeitos = {}
    with (diretorio / "efeitos_segmentados.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if (r["janela"], r["recorte"], r["familia"], r["significativo"]) != (
                "2026-08-10", "plano", "principal", "True"
            ) or r["grupo"] not in ACOES:
                continue
            chave = (r["plano"], r["grupo"])
            if chave in efeitos:
                raise ValueError("Evidência duplicada.")
            efeitos[chave] = Evidencia(numero(r["uplift"], maximo=ONE),
                                       numero(r["ic_bonf_inf"], maximo=ONE))
    if "mensal" not in ltv or not efeitos:
        raise ValueError("Saídas da campanha incompletas.")
    return ltv, efeitos


@dataclass(frozen=True)
class Politica:
    canais: dict
    ofertas: dict
    ltv: dict
    efeitos: dict
    resgate: Decimal
    orcamento: Decimal


def carregar_politica(arquivo, perfis):
    with arquivo.open(encoding="utf-8") as f:
        dados = json.load(f, parse_float=D)
    try:
        if dados["corte"] != "2026-09-30" or dados["horizonte_dias"] != 60:
            raise ValueError("Corte ou horizonte da política incompatível.")
        limiares = {"mensal": numero(dados["limiar"]["mensal"], maximo=ONE), "anual": None}
        if (dados["limiar"]["anual"] is not None or any(
                p.politica != dados["nome"] or p.limiar != limiares[p.plano] for p in perfis)):
            raise ValueError("Política e limiares do lote precisam corresponder ao arquivo de política.")
        efeitos = {}
        for acao in ACOES:
            central = numero(dados["efeito_central"][acao], maximo=ONE)
            inferior = numero(dados["efeito_conservador"][acao], maximo=central)
            efeitos["mensal", acao] = Evidencia(central, inferior)
        canais = {"push_email": (numero(dados["custo_contato"]), None, "Push e e-mail")}
        return Politica(
            canais, {a: numero(dados["oferta"][a]) for a in ACOES},
            {p: numero(dados["ltv"][p]) for p in limiares}, efeitos,
            numero(dados["resgate_padrao"], maximo=ONE), numero(dados["orcamento_mensal"]),
        )
    except (KeyError, TypeError) as exc:
        raise ValueError("Arquivo de política de retenção incompleto.") from exc


def decidir(perfil, cenario, ltv, efeitos, politica=None):
    candidato = []
    comparacao = []
    custo_canal, limite, rotulo = (politica.canais if politica else CANAL)[cenario.canal]
    base = custo_canal + cenario.infraestrutura_mes / cenario.mensagens_mes + cenario.custo_ia
    for acao, (nome, oferta) in ACOES.items():
        if politica:
            oferta = politica.ofertas[acao]
        prova = efeitos.get((perfil.plano, acao))
        if prova is None or perfil.plano not in ltv:
            comparacao.append({"nome": nome, "situacao": "Evidência insuficiente para este plano."})
            continue
        if politica and (not perfil.elegivel_acao or (oferta and not perfil.elegivel_oferta_paga)):
            status = ("Ação fora da elegibilidade do lote." if not perfil.elegivel_acao
                      else "Perfil abaixo do limiar da oferta paga.")
            comparacao.append({"nome": nome, "uplift": prova.uplift, "situacao": status})
            continue
        if oferta and cenario.resgate is None:
            comparacao.append({"nome": nome, "uplift": prova.uplift,
                               "situacao": "Informe a taxa de resgate para estimar o custo."})
            continue
        custo = base + oferta * (cenario.resgate or ZERO)
        reserva = base + oferta if politica else custo
        opcao = {
            "acao": acao, "nome": nome, "uplift": prova.uplift, "custo": custo, "reserva": reserva,
            "central": prova.uplift * ltv[perfil.plano] - custo,
            "conservador": prova.limite_inferior * ltv[perfil.plano] - custo,
        }
        candidato.append(opcao)
        if opcao["conservador"] <= ZERO:
            situacao = "Saldo conservador igual ou inferior a zero."
        elif reserva > cenario.orcamento:
            situacao = "Reserva acima do orçamento restante."
        else:
            situacao = "Saldo conservador positivo e custo dentro do orçamento."
        comparacao.append({**opcao, "situacao": situacao})
    saida = {"acao": None, "canal": rotulo, "opcoes": candidato, "comparacao": comparacao}
    if politica and not perfil.elegivel_acao:
        motivo = ("Plano sem evidência conclusiva para ação." if perfil.plano == "anual"
                  else "Renovação já desligada. O perfil está fora da política de ação.")
        return {**saida, "motivo": motivo}
    if not politica and (perfil.risco is None or perfil.limiar is None):
        return {**saida, "motivo": "Aguarde um score e um limiar válidos para este perfil."}
    if not politica and perfil.risco < perfil.limiar:
        return {**saida, "motivo": "Risco abaixo do limiar configurado para o perfil."}
    if limite is not None and cenario.contatos_usados >= limite:
        return {**saida, "motivo": "O canal já atingiu o limite mensal do case."}
    if not candidato:
        return {**saida, "motivo": "A campanha não oferece evidência suficiente para este plano."}
    viaveis = [a for a in candidato if a["conservador"] > ZERO and a["reserva"] <= cenario.orcamento]
    if not viaveis:
        motivo = "Nenhuma opção tem saldo conservador positivo e cabe no orçamento."
        if all(a["reserva"] > cenario.orcamento for a in candidato):
            motivo = "A reserva das ações avaliadas supera o orçamento restante."
        elif all(a["conservador"] <= ZERO for a in candidato):
            motivo = "As ações avaliadas têm saldo conservador igual ou inferior a zero."
        return {**saida, "motivo": motivo}
    melhor = max(viaveis, key=lambda x: x["conservador"])
    return {**saida, **melhor, "motivo": "A opção tem saldo conservador positivo e cabe no orçamento do cenário."}
