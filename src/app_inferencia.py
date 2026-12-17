"""Roda o XGBoost salvo no servidor do app, a cada consulta, sobre as variáveis do corte de cada código.

O modelo e o pré-processamento são os de `saidas/modelo/` (notebook 04, `modelo_saida.salvar`). As variáveis vêm de
`dados/processados/app_variaveis_corte_2026-09-30.parquet`, gravado por `python src/modelo_saida.py`: a matriz que o
modelo recebe, indexada pelo código do app (sem user_id). O app não treina nem recalcula variáveis dos dados brutos.
"""
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
MODELO = RAIZ / "saidas" / "modelo"
TOLERANCIA = 1e-6      # o JSON do app arredonda o score em 6 casas
AVISO_DIVERGENCIA = ("O score calculado agora não confere com o lote: os arquivos não são da mesma exportação. "
                     "Gere de novo com python src/modelo_saida.py e python src/motor_decisao.py. "
                     "A mensagem fica bloqueada até lá.")


class InferenciaXGB:
    def __init__(self, arquivo_variaveis, pasta_modelo=MODELO):
        import pandas as pd
        from modelo_saida import carregar
        self.modelo, prep, _ = carregar(pasta_modelo)
        self.variaveis = pd.read_parquet(arquivo_variaveis)
        if list(self.variaveis.columns) != prep["colunas"]:
            raise ValueError("As variáveis do app não seguem as colunas do pré-processamento do modelo.")
        if not self.variaveis.index.is_unique:
            raise ValueError("Código repetido nas variáveis do app.")

    def score(self, codigo):
        """Probabilidade de saída em 60 dias, calculada agora pelo modelo salvo."""
        if codigo not in self.variaveis.index:
            raise ValueError("Perfil sem variáveis do modelo.")
        linha = self.variaveis.loc[[codigo]].astype(float)
        return float(self.modelo.predict_proba(linha)[0, 1])

    def conferir(self, codigo, score_lote):
        """Score calculado agora e se ele confere com o score gravado no lote."""
        agora = self.score(codigo)
        confere = score_lote is not None and abs(agora - float(score_lote)) <= TOLERANCIA
        return {"score": agora, "score_lote": None if score_lote is None else float(score_lote),
                "confere": confere, "aviso": None if confere else AVISO_DIVERGENCIA,
                "modelo": "XGBoost salvo em saidas/modelo/"}
