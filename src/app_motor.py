"""Adapta o motor compartilhado à visão pseudonimizada do app."""
import math

import pandas as pd

from app_decisao import D, numero
from motor_decisao import COLUNAS_DECISAO, ler_politica, premissas, recomendar

ACOES = {"desafio": "Desafio de treino", "cupom": "Cupom mensal",
         "plano_treino": "Plano de treino · teste anual", "nao_contatar": "Sem contato"}
CANAIS = {"push_email": "Push e e-mail", "whatsapp": "WhatsApp", "cs": "Atendimento de CS",
          "nenhum": "Sem canal"}
CAMPOS_CLIENTE = ["plano", "segmento", "renovacao_desligada", "elegivel_acao", "elegivel_oferta_paga"]


class MotorApp:
    def __init__(self, arquivo_politica, perfis, arquivo_decisao=None, arquivo_chave=None):
        self.politica = ler_politica(arquivo_politica)
        p = self.politica
        if (p.get("corte") != "2026-09-30" or p.get("horizonte_dias") != 60
                or any(c.politica != p["nome"] or c.limiar != _limiar(p, c.plano) for c in perfis)):
            raise ValueError("Política e limiares do lote precisam corresponder ao arquivo de política.")
        self.premissas = premissas(p)
        self.orcamento = numero(p["orcamento_mensal"])
        self.resgate = numero(p["resgate_padrao"], maximo=D("1"))
        if bool(arquivo_decisao) != bool(arquivo_chave):
            raise ValueError("Informe juntos o Parquet de decisões e a chave local de códigos.")
        self.decisao, self.chave, self.dias_renovacao = None, {}, {}
        self.perfil_inicial = None
        if arquivo_decisao:
            self.decisao, self.chave = _carregar_lote(arquivo_decisao, arquivo_chave, perfis)
            codigos = {uid: codigo for codigo, uid in self.chave.items()}
            rotina = self.decisao[self.decisao["grupo"].eq("tratamento") & self.decisao["acao"].eq("desafio")]
            if not rotina.empty:
                self.perfil_inicial = codigos[rotina["user_id"].iloc[0]]
            if "dias_ate_renovacao" in self.decisao:
                self.dias_renovacao = {
                    codigos[uid]: int(dias)
                    for uid, dias in self.decisao[["user_id", "dias_ate_renovacao"]].itertuples(index=False, name=None)
                    if pd.notna(dias) and 0 <= dias <= 400
                }

    @property
    def operacional(self):
        return self.decisao is not None

    def avaliar(self, perfil, saldo, resgate, custo_adicional):
        cliente = {"plano": perfil.plano, "renovacao_desligada": perfil.renovacao_desligada,
                   "elegivel_acao": perfil.elegivel_acao, "elegivel_oferta_paga": perfil.elegivel_oferta_paga}
        if self.operacional:
            cliente["user_id"] = self.chave[perfil.codigo]
            r = recomendar(cliente, self.premissas, decisao=self.decisao)
            if r["origem"] != "lote":
                raise ValueError("Perfil sem decisão registrada no lote.")
        else:
            p = premissas(self.politica, resgate=float(resgate), custo_ia=float(custo_adicional))
            r = recomendar(cliente, p, saldo=float(saldo))
        plano = r["acao"]
        efeito, valor = (float(r[k]) if math.isfinite(r[k]) else None for k in ("efeito", "valor"))
        return {"acao": None if plano == "nao_contatar" else plano, "nome": ACOES[plano],
                "canal": CANAIS[r["canal"]], "motivo": r["motivo"],
                "grupo": r["grupo"], "braco_canal": r["braco_canal"], "origem": r["origem"],
                "custo": float(r["custo_esperado"]), "reserva": float(r["reserva"]),
                "uplift": efeito, "valor": valor, "comparacao": []}


def _limiar(politica, plano):
    limiar = politica["limiar"][plano]
    return None if limiar is None else numero(limiar, maximo=D("1"))


def _carregar_lote(arquivo_decisao, arquivo_chave, perfis):
    decisao = pd.read_parquet(arquivo_decisao)
    chave = pd.read_parquet(arquivo_chave)
    ids = {"user_id", "codigo"}
    if not ids <= set(chave) or not {"user_id", "score_churn", *CAMPOS_CLIENTE, *COLUNAS_DECISAO} <= set(decisao):
        raise ValueError("Colunas obrigatórias ausentes no Parquet de decisão ou na chave.")
    if (chave[["user_id", "codigo"]].isna().any().any() or decisao["user_id"].isna().any()
            or not chave["codigo"].is_unique or not chave["user_id"].is_unique or not decisao["user_id"].is_unique
            or set(chave["codigo"]) != {p.codigo for p in perfis} or set(chave["user_id"]) != set(decisao["user_id"])):
        raise ValueError("A chave, os perfis e as decisões devem cobrir o mesmo lote, sem duplicatas.")
    por_codigo = chave.set_index("codigo")["user_id"].to_dict()
    ordenado = decisao.sort_values(["score_churn", "user_id"], ascending=[False, True])
    codigos_esperados = {f"CASO-{i:05d}": uid for i, uid in enumerate(ordenado["user_id"], 1)}
    if por_codigo != codigos_esperados:
        raise ValueError("A chave de códigos não corresponde à ordem de exportação dos scores.")
    registros = decisao.set_index("user_id").to_dict("index")
    for perfil in perfis:
        r = registros[por_codigo[perfil.codigo]]
        if (not math.isfinite(r["score_churn"]) or D(str(round(float(r["score_churn"]), 6))) != perfil.risco
                or any(pd.isna(r[c]) or r[c] != getattr(perfil, c) for c in CAMPOS_CLIENTE)):
            raise ValueError("Scores e decisões devem ser da mesma geração do lote.")
    if (not decisao["acao"].isin(ACOES).all() or not decisao["canal"].isin(CANAIS).all()
            or not decisao.loc[decisao["grupo"].isin(["controle", "controle_anual"]), "acao"].eq("nao_contatar").all()):
        raise ValueError("O lote contém uma decisão inválida ou contato atribuído ao controle.")
    return decisao, por_codigo
