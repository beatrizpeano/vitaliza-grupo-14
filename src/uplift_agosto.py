"""ITT da campanha randomizada; não usa abertura/clique para selecionar participantes."""
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
def analisar(brutos, saida):
    c=pd.read_csv(brutos/'campanha_ago26.csv'); a=pd.read_csv(brutos/'assinaturas.csv')
    d=c.merge(a[['user_id','plano_atual','data_fim']],on='user_id',validate='one_to_one')
    assert len(d)==len(c)==14120
    fim=pd.to_datetime(d.data_fim,errors='raise'); d['churn']=fim.between('2026-08-10','2026-09-30')
    rows=[]
    for plano in ['todos','mensal','anual']:
        x=d if plano=='todos' else d[d.plano_atual==plano]
        ctrl=x[x.grupo=='controle'].churn; p0=ctrl.mean()
        for g in ['controle','conteudo','desafio','cupom']:
            z=x[x.grupo==g]; p=z.churn.mean(); u=p0-p
            se=np.sqrt(p0*(1-p0)/len(ctrl)+p*(1-p)/len(z)) if g!='controle' else 0
            custo=0 if g=='controle' else .01
            if g=='cupom': custo+=np.where(z.oferta=='30pct_3_meses',35.91,25).mean()
            rows.append(dict(plano=plano,grupo=g,n=len(z),saidas=int(z.churn.sum()),churn=p,uplift=u,ic95_inf=u-1.96*se,ic95_sup=u+1.96*se,custo_max_por_pessoa=custo,retidos_incrementais=u*len(z)))
    r=pd.DataFrame(rows); saida.mkdir(parents=True,exist_ok=True); r.to_csv(saida/'efeitos.csv',index=False)
    s=r[r.grupo!='controle'].copy(); ltv=(405500.81/14753-4.20)/.066
    for v in [100,200,ltv]: s[f'valor_liquido_por_pessoa_LTV_{v:.2f}']=s.uplift*v-s.custo_max_por_pessoa
    s.to_csv(saida/'sensibilidade.csv',index=False); print(r.to_string(index=False)); return r
if __name__=='__main__': analisar(ROOT/'dados/brutos',ROOT/'saidas/uplift')
