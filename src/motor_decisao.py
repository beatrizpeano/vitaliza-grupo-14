"""Motor de decisão de retenção: quem contatar, com qual ação e por qual canal.

Uma só fonte de regras para o lote inteiro (alocar) e para um cliente (decidir_cliente).
O app chama recomendar: para quem está no lote, devolve a decisão gravada (controle, piloto de canal e orçamento incluídos);
para um caso fora do lote, avalia o cliente com o saldo disponível.

Entradas (notebook 04 e campanha de agosto):
- dados/processados/scores_corte_2026-09-30.parquet: score e elegibilidade de cada ativo (src/modelo_saida.py);
- saidas/modelo/politica.json: efeitos medidos entre os mensais com a renovação ligada, LTV e oferta.

Regras:
- ação só para quem o lote marca em elegivel_acao (mensal com a renovação ligada); cupom só para elegivel_oferta_paga;
- quem desligou a renovação não recebe ação: na campanha, todos saíram, com ou sem cupom;
- "não acordar" (exclusão prudencial): anual que já desligou a renovação não recebe contato. Na campanha de agosto,
  entre os anuais que renovavam na janela e já tinham desligado a renovação em 09/08, saíram 96,1% sem contato (122/127)
  e 98,4% com contato (367/373, p = 0,16): o contato não teve benefício demonstrado nessa amostra. Isso não prova efeito
  nulo, e desligar a renovação não prova decisão irreversível. O sinal de "sleeping dog" aparece nos Adormecidos anuais
  com a renovação ligada (13,2% sem contato, 32,6% com, p = 0,03; exploratório, amostra pequena, sem correção para
  múltiplos testes, medido com conteúdo, desafio e cupom, não com o plano de treino; separação da Luisa no PR #20);
- anual com a renovação ligada: efeito inconclusivo; os de maior risco entram num teste sorteado de oferta sem custo
  (plano de treino). Em 30/09 são 15: demonstração operacional do fluxo, sem disparo real até haver um protocolo do
  anual pré-especificado e aprovado, e sem poder para medir efeito;
- valor esperado = efeito × LTV − custo esperado (canal + IA + oferta × resgate); vale a ação de maior valor positivo;
- o orçamento reserva a oferta inteira; quando falta, o cupom fica com os de maior score;
- canal padrão push e e-mail, onde o efeito foi medido. O piloto de canais (CS e WhatsApp sorteados entre os tratados
  de maior score, contra push e e-mail) está adiado: alocar(teto=TETO) o liga, nos tetos do enunciado;
- um grupo de controle sorteado de 1.600 elegíveis fica sem contato, para medir o uplift real com poder de 80%
  (tamanho_amostra: o efeito esperado de 3,04 p.p. pede cerca de 1.550 por braço).

Uso, na raiz do projeto, depois de src/modelo_saida.py: python src/motor_decisao.py
"""
import json
from dataclasses import dataclass
from math import erf
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
PROC = RAIZ / "dados" / "processados"
SAIDA = RAIZ / "saidas" / "decisao"

# Enunciado, seção 03: push com custo desprezível e e-mail a R$ 0,01; WhatsApp R$ 0,40 (1.500/mês); CS R$ 18 (300/mês)
CANAIS = {"push_email": 0.01, "whatsapp": 0.40, "cs": 18.00}
TETO = {"whatsapp": 1500, "cs": 300}
ORCAMENTO = 40000.0          # por mês, já com descontos e IA
# Custo de IA por mensagem, medido: chamada real do app ao gemini-3.1-flash-lite (PR #9) com 182 tokens de entrada e
# 32 de saída; tarifa do nível padrão, US$ 0,25 e US$ 1,50 por milhão (ai.google.dev/gemini-api/docs/pricing,
# consultada em 16/12/2026); câmbio de R$ 5,74 (11/12/2026). Substitui a premissa de R$ 0,05.
TOKENS_MENSAGEM = {"entrada": 182, "saida": 32}
TARIFA_IA_USD_1M = {"entrada": 0.25, "saida": 1.50}
CAMBIO_BRL_USD = 5.74
CUSTO_IA = sum(TOKENS_MENSAGEM[k] * TARIFA_IA_USD_1M[k] for k in TOKENS_MENSAGEM) / 1e6 * CAMBIO_BRL_USD  # R$ 0,00054
LIMIAR_TESTE_ANUAL = 0.40    # anuais com a renovação ligada a partir desse score entram no teste (15 em 30/09)
MOTIVO_NAO_ACORDAR = ("não acordar: anual que já desligou a renovação; exclusão prudencial. Na campanha de agosto, entre "
                      "os anuais que renovavam na janela e já tinham desligado em 09/08, 96% saíram sem contato e 98% com "
                      "contato: sem benefício demonstrado do contato nessa amostra")
SAIDA_CONTROLE = 0.1168      # campanha de agosto: saída no controle dos mensais com renovação ligada (11,7%)
TRANSFERENCIA = 0.75         # parte do efeito medido que se espera repetir fora da campanha (premissa do grupo)
CONTROLE_MENSAL = 1600       # elegíveis no controle; ver tamanho_amostra
PILOTO_CANAL = {"whatsapp": 0, "cs": 0}   # piloto de canais adiado; com TETO, volta nos tetos do enunciado
COLUNAS_DECISAO = ["grupo", "braco_canal", "acao", "canal", "efeito", "custo_esperado", "reserva", "valor", "motivo"]


@dataclass(frozen=True)
class Premissas:
    efeito: dict             # ação -> queda absoluta da saída entre os mensais com renovação ligada
    ltv: float               # LTV de margem do mensal
    oferta: dict             # ação -> custo da oferta (R$)
    resgate: float           # fração dos cupons resgatados
    custo_ia: float = CUSTO_IA
    canais: dict = None      # canal -> custo por contato; push e e-mail vem do politica.json


def ler_politica(arquivo=RAIZ / "saidas" / "modelo" / "politica.json"):
    return json.loads(Path(arquivo).read_text(encoding="utf-8"))


def premissas(politica, estimativa="conservador", resgate=None, custo_ia=CUSTO_IA):
    """Premissas a partir do politica.json: 'conservador' usa o limite inferior com Bonferroni; 'central', o uplift medido."""
    contato = float(politica["custo_contato"])
    if abs(contato - CANAIS["push_email"]) > 1e-9:
        raise ValueError(f"custo_contato do politica.json (R$ {contato}) difere do enunciado (R$ {CANAIS['push_email']})")
    efeito = politica[f"efeito_{estimativa}"]
    return Premissas(efeito={a: float(v) for a, v in efeito.items()}, ltv=float(politica["ltv"]["mensal"]),
                     oferta={a: float(v) for a, v in politica["oferta"].items()},
                     resgate=float(politica["resgate_padrao"] if resgate is None else resgate), custo_ia=custo_ia,
                     canais={**CANAIS, "push_email": contato})


def _opcao(acao, canal, p):
    contato = p.canais[canal] + p.custo_ia
    custo = contato + p.oferta[acao] * p.resgate
    return {"acao": acao, "canal": canal, "efeito": p.efeito[acao], "custo_esperado": custo,
            "reserva": contato + p.oferta[acao], "valor": p.efeito[acao] * p.ltv - custo}


def decidir_cliente(cliente, p, canal="push_email", saldo=None):
    """Avaliação econômica de um assinante (mapeamento com plano, renovacao_desligada, elegivel_acao e elegivel_oferta_paga).

    Com saldo, só valem ações cuja reserva cabe nele: sem saldo para o cupom, fica o desafio; sem saldo para o contato,
    nenhuma ação. Não sabe do controle nem do piloto de canal: para quem está no lote, o app usa recomendar.
    """
    nada = {"acao": "nao_contatar", "canal": "nenhum", "efeito": 0.0, "custo_esperado": 0.0, "reserva": 0.0, "valor": 0.0}
    if not cliente["elegivel_acao"]:
        if cliente["plano"] == "anual" and cliente.get("renovacao_desligada"):
            return {**nada, "motivo": MOTIVO_NAO_ACORDAR}
        if cliente["plano"] == "anual":
            return {**nada, "motivo": "anual: efeito da campanha inconclusivo"}
        return {**nada, "motivo": "renovação já desligada: na amostra da campanha, todos saíram, com ou sem cupom"}
    acoes = ["desafio"] + (["cupom"] if cliente["elegivel_oferta_paga"] else [])
    opcoes = [o for o in (_opcao(a, canal, p) for a in acoes) if o["valor"] > 0]
    if not opcoes:
        return {**nada, "motivo": "valor esperado não cobre o custo"}
    cabe = [o for o in opcoes if saldo is None or o["reserva"] <= saldo + 1e-9]
    if not cabe:
        return {**nada, "motivo": "sem saldo no orçamento para o contato"}
    melhor = max(cabe, key=lambda o: o["valor"])
    if len(cabe) < len(opcoes) and melhor["valor"] < max(o["valor"] for o in opcoes):
        return {**melhor, "motivo": "cupom sem orçamento: desafio"}
    return {**melhor, "motivo": "maior valor esperado entre as ações permitidas"}


def recomendar(cliente, p, decisao=None, saldo=None):
    """Recomendação operacional para o app.

    Quem está no lote decidido (decisao_corte_*.parquet, com user_id) recebe a decisão gravada: controle, teste do anual,
    piloto de canal e orçamento já resolvidos. Um caso fora do lote é avaliado por decidir_cliente com o saldo disponível.
    """
    if decisao is not None:
        linha = decisao.loc[decisao["user_id"].eq(cliente.get("user_id"))]
        if len(linha):
            r = linha.iloc[0]
            return {**{c: r[c] for c in COLUNAS_DECISAO}, "origem": "lote"}
    return {**decidir_cliente(cliente, p, saldo=saldo), "grupo": "fora_do_lote", "braco_canal": "", "origem": "avaliacao"}


def tamanho_amostra(p0, efeito, z_alfa=1.959964, z_poder=0.841621):
    """Pessoas por braço para detectar uma queda de `efeito` na saída `p0` (bilateral 5%, poder 80%)."""
    p1 = p0 - efeito
    media = (p0 + p1) / 2
    return int(np.ceil(((z_alfa * np.sqrt(2 * media * (1 - media)) + z_poder * np.sqrt(p0 * (1 - p0) + p1 * (1 - p1)))
                        / efeito) ** 2))


def poder(n_tratado, n_controle, p0, efeito, z_alfa=1.959964):
    """Poder do teste (bilateral 5%) para uma queda de `efeito` na saída `p0`, com braços de tamanhos diferentes."""
    if min(n_tratado, n_controle) == 0 or efeito <= 0:
        return 0.0
    p1 = p0 - efeito
    z = efeito / np.sqrt(p0 * (1 - p0) / n_controle + p1 * (1 - p1) / n_tratado) - z_alfa
    return float(0.5 * (1 + erf(z / np.sqrt(2))))


def _sortear(idx, n, rng):
    return pd.Index(rng.choice(np.asarray(idx), size=min(n, len(idx)), replace=False)) if n > 0 else pd.Index([])


def alocar(lote, p, orcamento=ORCAMENTO, n_controle=CONTROLE_MENSAL, teto=PILOTO_CANAL, semente=42):
    """Decide o lote inteiro dentro do orçamento e dos tetos de canal. Devolve uma linha por assinante."""
    rng = np.random.default_rng(semente)
    d = lote.rename(columns={"motivo": "motivo_lote"})
    d = d.sort_values(["score_churn", "user_id"], ascending=[False, True]).set_index("user_id", drop=False)
    dec = pd.DataFrame([decidir_cliente(c, p) for c in d.to_dict("records")], index=d.index)
    d = d.join(dec)
    d["grupo"] = np.where(d["acao"].eq("nao_contatar"), "fora", "tratamento")
    d["braco_canal"] = ""

    # 1. controle sorteado entre os elegíveis, proporcional à elegibilidade à oferta paga
    elegiveis = d[d["elegivel_acao"]]
    n_controle = min(n_controle, len(elegiveis))
    for paga, g in elegiveis.groupby("elegivel_oferta_paga"):
        ctl = _sortear(g.index, int(round(n_controle * len(g) / len(elegiveis))), rng)
        d.loc[ctl, ["grupo", "acao", "canal", "motivo"]] = ["controle", "nao_contatar", "nenhum", "controle sorteado (sem contato)"]
        d.loc[ctl, ["efeito", "custo_esperado", "reserva", "valor"]] = 0.0

    # 2. anual que já desligou a renovação: "não acordar", exclusão prudencial sem contato
    nao_acordar = d.index[d["plano"].eq("anual") & d["renovacao_desligada"]]
    d.loc[nao_acordar, ["grupo", "acao", "canal", "motivo"]] = ["nao_acordar", "nao_contatar", "nenhum", MOTIVO_NAO_ACORDAR]
    d.loc[nao_acordar, ["efeito", "custo_esperado", "reserva", "valor"]] = 0.0

    # 3. teste sorteado no anual de maior risco que ainda não desligou a renovação: metade recebe o plano de treino
    #    (sem custo direto), metade fica de controle
    anual = d[d["plano"].eq("anual") & ~d["renovacao_desligada"] & d["score_churn"].ge(LIMIAR_TESTE_ANUAL)]
    trat = _sortear(anual.index, len(anual) // 2, rng)
    d.loc[anual.index, ["grupo", "motivo"]] = ["controle_anual", "teste do anual: controle sorteado (demonstração operacional)"]
    d.loc[trat, ["grupo", "acao", "canal", "motivo"]] = ["teste_anual", "plano_treino", "push_email", "teste do anual: demonstração operacional, sem disparo real até protocolo aprovado"]
    d.loc[trat, ["custo_esperado", "reserva"]] = p.canais["push_email"] + p.custo_ia
    d.loc[trat, ["efeito", "valor"]] = np.nan                     # efeito no anual ainda não medido

    # 4. orçamento: o cupom ocupa o que sobra; os de menor score passam para o desafio
    cupom = d.index[d["acao"].eq("cupom")]                        # já em ordem de score
    while d["reserva"].sum() > orcamento + 1e-9 and len(cupom):
        excesso = d["reserva"].sum() - orcamento
        passo = int(np.ceil(excesso / (p.oferta["cupom"] - p.oferta["desafio"])))
        troca, cupom = cupom[-passo:], cupom[:-passo]
        d.loc[troca, list(_opcao("desafio", "push_email", p))] = pd.DataFrame(
            [_opcao("desafio", "push_email", p)] * len(troca), index=troca)
        d.loc[troca, "motivo"] = "cupom sem orçamento: desafio"
    if d["reserva"].sum() > orcamento + 1e-9:
        raise ValueError("Orçamento não cobre nem os contatos sem oferta.")

    # 5. piloto de canal entre os tratados de maior score: CS e WhatsApp sorteados; o resto da piscina fica em
    #    push e e-mail e é o braço de comparação (mesma faixa de score, mesmo sorteio)
    tratados = d.index[d["grupo"].eq("tratamento")]
    piscina = tratados[: 2 * sum(teto.values())]
    d.loc[piscina, ["grupo", "braco_canal", "motivo"]] = ["piloto_canal", "push_email", "piloto de canal: braço push e e-mail"]
    livres = piscina
    for canal in ["cs", "whatsapp"]:
        n = int(len(piscina) * teto[canal] / (2 * sum(teto.values()))) if sum(teto.values()) else 0
        sel = _sortear(livres, n, rng)
        livres = livres.difference(sel)
        for acao, g in d.loc[sel].groupby("acao"):
            o = _opcao(acao, canal, p)
            d.loc[g.index, list(o)] = pd.DataFrame([o] * len(g), index=g.index)
        d.loc[sel, ["braco_canal", "motivo"]] = [canal, f"piloto de canal: braço {canal} (experimental)"]
    # o teste de canal pode estourar o orçamento por pouco; se estourar, devolve cupons ao desafio pelo menor score
    while d["reserva"].sum() > orcamento + 1e-9:
        c = d.index[d["acao"].eq("cupom")]
        if not len(c):
            raise ValueError("Orçamento não cobre os braços de teste de canal.")
        u = c[-1]
        o = _opcao("desafio", d.at[u, "canal"], p)
        d.loc[u, list(o)] = pd.Series(o)
        d.at[u, "motivo"] = "cupom sem orçamento: desafio"
    return d.reset_index(drop=True)


def resumir(dec, p):
    """KPIs de um cenário: contatos, custo, retidos estimados, valor líquido e retorno.

    margem_incremental_estimada = retidos estimados × LTV de margem do mensal: potencial de margem, não receita nem caixa.
    poder_teste = poder de detectar, entre os mensais tratados e o controle mensal, o efeito do desafio no cenário
    × TRANSFERENCIA, com a saída do controle da campanha.
    custo_piloto_canal = quanto WhatsApp e CS custam a mais do que push e e-mail para as mesmas pessoas (o custo de aprender);
    como os braços usam o mesmo efeito do push, valor_liquido_sem_piloto = valor_liquido + custo_piloto_canal.
    """
    contato = dec[~dec["acao"].eq("nao_contatar")]
    medido = contato[contato["efeito"].notna()]
    retidos = float(medido["efeito"].sum())
    custo = float(contato["custo_esperado"].sum())
    caros = contato[contato["canal"].isin(["whatsapp", "cs"])]
    piloto = float((caros["canal"].map(p.canais) - p.canais["push_email"]).sum())
    tratados_mensais = int(contato["acao"].isin(["desafio", "cupom"]).sum())
    controle_mensal = int(dec["grupo"].eq("controle").sum())
    return {
        "elegiveis_acao": int(dec["elegivel_acao"].sum()), "contatados": len(contato),
        "desafios": int(contato["acao"].eq("desafio").sum()), "cupons": int(contato["acao"].eq("cupom").sum()),
        "teste_anual": int(contato["acao"].eq("plano_treino").sum()),
        "piloto_canal": int(dec["grupo"].eq("piloto_canal").sum()),
        "whatsapp": int(contato["canal"].eq("whatsapp").sum()), "cs": int(contato["canal"].eq("cs").sum()),
        "controle_mensal": controle_mensal, "controle_anual": int(dec["grupo"].eq("controle_anual").sum()),
        "nao_acordar": int(dec["grupo"].eq("nao_acordar").sum()),
        "custo_esperado": custo, "custo_piloto_canal": piloto, "reserva": float(dec["reserva"].sum()),
        "poder_teste": poder(tratados_mensais, controle_mensal, SAIDA_CONTROLE, p.efeito["desafio"] * TRANSFERENCIA),
        "retidos_estimados": retidos, "margem_incremental_estimada": retidos * p.ltv,
        "valor_liquido": retidos * p.ltv - custo,
        "valor_liquido_sem_piloto": retidos * p.ltv - custo + piloto,
        "retorno_por_real": (retidos * p.ltv - custo) / custo if custo else np.nan,
        "custo_por_retido": custo / retidos if retidos else np.nan,
    }


CENARIOS = {  # nome: (estimativa do efeito, resgate do cupom)
    "conservador": ("conservador", 0.25),
    "base": ("central", 0.25),
    "otimista": ("central", 0.10),
}


def cenarios(lote, politica, custo_ia=CUSTO_IA, **kw):
    linhas, decisoes = [], {}
    for nome, (est, resgate) in CENARIOS.items():
        p = premissas(politica, est, resgate, custo_ia)
        decisoes[nome] = alocar(lote, p, **kw)
        linhas.append({"cenario": nome, "efeito": est, "resgate": resgate, "custo_ia": custo_ia,
                       "efeito_desafio": p.efeito["desafio"], "efeito_cupom": p.efeito["cupom"], **resumir(decisoes[nome], p)})
    return pd.DataFrame(linhas).set_index("cenario"), decisoes


def main():
    lote = pd.read_parquet(PROC / "scores_corte_2026-09-30.parquet")
    politica = ler_politica()
    print(f"lote: {len(lote):,} ativos | elegíveis a ação: {int(lote['elegivel_acao'].sum()):,} | "
          f"a oferta paga: {int(lote['elegivel_oferta_paga'].sum()):,}".replace(",", "."))
    tab, dec = cenarios(lote, politica)
    assert all(len(d) == len(lote) for d in dec.values())
    SAIDA.mkdir(parents=True, exist_ok=True)
    tab.round(4).to_csv(SAIDA / "cenarios.csv")
    base = dec["base"]
    (base.groupby(["grupo", "plano", "acao", "canal"]).agg(assinantes=("user_id", "size"), custo_esperado=("custo_esperado", "sum"),
                                                          reserva=("reserva", "sum"), retidos_estimados=("efeito", "sum"))
         .round(2).to_csv(SAIDA / "resumo_base.csv"))
    (base.groupby(["segmento", "acao"]).size().unstack(fill_value=0).to_csv(SAIDA / "base_por_segmento.csv"))
    # braços do piloto de canal, quando ligado: mesma faixa de score, sorteados
    piloto = base[base["grupo"].eq("piloto_canal")]
    if len(piloto):
        (piloto.groupby("braco_canal")
             .agg(assinantes=("user_id", "size"), score_medio=("score_churn", "mean"), score_min=("score_churn", "min"),
                  cupons=("acao", lambda s: int(s.eq("cupom").sum())), custo_esperado=("custo_esperado", "sum"))
             .round(4).to_csv(SAIDA / "piloto_canal.csv"))
    else:
        (SAIDA / "piloto_canal.csv").unlink(missing_ok=True)
    efeito = politica["efeito_central"]["desafio"] * TRANSFERENCIA
    minimo = tamanho_amostra(SAIDA_CONTROLE, efeito)
    tratados = int(base["acao"].isin(["desafio", "cupom"]).sum())
    controle = int(base["grupo"].eq("controle").sum())
    assert min(tratados, controle) >= minimo, "um dos braços do teste ficou abaixo do tamanho mínimo"
    print(f"teste da ação: {tratados:,} tratados e {controle:,} no controle | mínimo por braço para 80% de poder "
          f"({efeito:.2%} de queda): {minimo:,} | poder: {poder(tratados, controle, SAIDA_CONTROLE, efeito):.0%}"
          .replace(",", "."))
    base.to_parquet(PROC / "decisao_corte_2026-09-30.parquet")      # com user_id: fora do git
    print(tab.T.to_string())
    print("gravado:", sorted(x.name for x in SAIDA.iterdir()), "e dados/processados/decisao_corte_2026-09-30.parquet")


if __name__ == "__main__":
    main()
