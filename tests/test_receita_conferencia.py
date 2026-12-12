import sys, unittest
from pathlib import Path
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from receita_conferencia import calcular_receita, valor_numerico
class ReceitaTest(unittest.TestCase):
    def test_moeda(self):
        self.assertEqual(valor_numerico(pd.Series(['R$ 1.239,90','239.90','-39.90'])).tolist(),[1239.9,239.9,-39.9])
    def test_desconto_recusa_duplicata_e_futuro(self):
        a=pd.DataFrame({'plano':['anual'],'canal_cobranca':['web_cartao']},index=pd.Index([1],name='user_id'))
        p=pd.DataFrame([[1,1,'2026-09-01 12:00:00','239.90','cartao','aprovado',1], [2,1,'2026-09-01 12:00:00','239.90','cartao','aprovado',1], [3,1,'2026-09-15 12:00:00','299.90','cartao','recusado',2], [4,1,'2026-10-01 12:00:00','299.90','cartao','aprovado',1]],columns=['pagamento_id','user_id','data_hora','valor','metodo','status','tentativa'])
        d,audit=calcular_receita(a,p)
        self.assertAlmostEqual(d.equivalente_liq_mes.iloc[0],239.9/12*.965)
        self.assertEqual(audit['pagamentos_apos_deduplicacao'],3)
        self.assertEqual(audit['pagamentos_ate_corte'],2)
        p.loc[len(p)]=[5,1,'2026-09-20 12:00:00','-239.90','cartao','estornado',1]
        d,_=calcular_receita(a,p)
        self.assertTrue(pd.isna(d.equivalente_liq_mes.iloc[0]))
    def test_corte_utc_e_ciclo_antigo(self):
        a=pd.DataFrame({'plano':['mensal','mensal'],'canal_cobranca':['web_cartao']*2},index=pd.Index([1,2],name='user_id'))
        p=pd.DataFrame([[1,1,'2026-10-01T02:30:00Z','39.90','cartao','aprovado',1],[2,2,'2026-01-01 12:00:00','34.90','cartao','aprovado',1]],columns=['pagamento_id','user_id','data_hora','valor','metodo','status','tentativa'])
        d,_=calcular_receita(a,p)
        self.assertAlmostEqual(d.loc[1,'equivalente_liq_mes'],39.9*.965)
        self.assertTrue(pd.isna(d.loc[2,'equivalente_liq_mes']))
if __name__=='__main__': unittest.main()
