"""Executar após notebook 01. Segmentos são opcionais e devem ser da versão final."""
from pathlib import Path
import argparse, json
import pandas as pd
from receita_conferencia import calcular_receita

def main():
    raiz=Path(__file__).resolve().parents[1]
    p=argparse.ArgumentParser()
    p.add_argument('--brutos',type=Path,default=raiz/'dados/brutos')
    p.add_argument('--processados',type=Path,default=raiz/'dados/processados')
    p.add_argument('--segmentos',type=Path)
    p.add_argument('--saida',type=Path,default=raiz/'saidas/financeiro')
    args=p.parse_args()
    periodos=pd.read_parquet(args.processados/'assinaturas_periodos.parquet')
    corte=pd.Timestamp('2026-09-30')
    ativos=periodos[(periodos.inicio_pago<=corte)&(periodos.fim.isna()|(periodos.fim>corte))].set_index('user_id')
    pg=pd.read_csv(args.brutos/'pagamentos.csv',dtype={'valor':str})
    d,auditoria=calcular_receita(ativos,pg)
    args.saida.mkdir(parents=True,exist_ok=True)
    if args.segmentos:
        s=pd.read_parquet(args.segmentos)
        if not s.index.is_unique or set(s.index)!=set(d.index) or s.segmento.isna().any():
            raise ValueError('Segmentos devem conter exatamente os ativos, sem duplicatas ou nulos')
        d=d.join(s[['segmento']],validate='one_to_one')
        resumo=d.groupby('segmento',observed=True).apply(lambda g: pd.Series({
            'assinantes':len(g),'estimados':int(g.elegivel.sum()),
            'preco_cheio_comparavel':g.loc[g.elegivel,'preco_cheio_liq_mes'].sum(),
            'equivalente_liq_mes':g.equivalente_liq_mes.sum(min_count=1),
            'diferenca_mes':g.diferenca_mes.sum(min_count=1)}))
        resumo.to_csv(args.saida/'comparacao_por_segmento.csv')
        auditoria['segmentacao']='arquivo fornecido; sem reagrupamento'
    else:
        auditoria['segmentacao']='não aplicada; aguardando versão final do grupo'
    (args.saida/'validacao_receita.json').write_text(json.dumps(auditoria,ensure_ascii=False,indent=2),encoding='utf-8')
    resumo=d.groupby('plano').apply(lambda g: pd.Series({'assinantes':len(g),'estimados':int(g.elegivel.sum()),'preco_cheio_comparavel':g.loc[g.elegivel,'preco_cheio_liq_mes'].sum(),'equivalente_liq_mes':g.equivalente_liq_mes.sum(min_count=1),'diferenca_mes':g.diferenca_mes.sum(min_count=1)}))
    resumo.to_csv(args.saida/'comparacao_por_plano.csv')
    print(json.dumps(auditoria,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
