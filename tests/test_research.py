import unittest
import numpy as np
import pandas as pd
from research import ASSETS,STRATEGIES,validate_prices,targets,backtest,risk_parity,metrics

class ResearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rng=np.random.default_rng(42); idx=pd.bdate_range('2019-01-01','2022-12-31')
        cls.p=pd.DataFrame(100*np.exp(np.cumsum(rng.normal(.0003,.01,(len(idx),len(ASSETS))),axis=0)),index=idx,columns=ASSETS)
    def test_long_only(self):
        for name in STRATEGIES:
            t=targets(self.p,name); self.assertTrue((t.values>=0).all()); self.assertTrue((t.sum(axis=1)<=1+1e-10).all())
    def test_future_data_invariance(self):
        for name in STRATEGIES:
            a=targets(self.p,name); b=targets(self.p.loc[:'2021-06-15'],name); pd.testing.assert_frame_equal(a.loc[b.index],b,check_freq=False)
    def test_execution_lag(self):
        t=targets(self.p,STRATEGIES[-1]); ends=self.p.groupby(self.p.index.to_period('M')).tail(1).index
        self.assertTrue(all(self.p.index[self.p.index.get_loc(d)-1] in ends for d in t.index))
    def test_first_trade(self):
        s,_=backtest(self.p,STRATEGIES[0]); self.assertAlmostEqual(s.iloc[0].gross,0.); self.assertAlmostEqual(s.iloc[0].net,-s.iloc[0].cost)
    def test_cost_accounting(self):
        s,_=backtest(self.p,STRATEGIES[-1]); np.testing.assert_allclose(s.net,(1+s.gross)*(1-s.cost)-1); np.testing.assert_allclose(s.cost,s.turnover*5/10000)
    def test_cost_drag(self):
        a,_=backtest(self.p,STRATEGIES[-1],cost_bps=0); b,_=backtest(self.p,STRATEGIES[-1],cost_bps=30); self.assertGreater(a.nav.iloc[-1],b.nav.iloc[-1])
    def test_risk_parity(self):
        cov=np.array([[.04,.012,.003],[.012,.09,.005],[.003,.005,.01]])
        w=risk_parity(cov); rc=w*(cov@w); np.testing.assert_allclose(rc/rc.sum(),np.ones(3)/3,atol=1e-5)
    def test_metrics_and_bad_input(self):
        s,_=backtest(self.p,STRATEGIES[0]); self.assertTrue(all(np.isfinite(v) for v in metrics(s.net).values()))
        with self.assertRaises(ValueError): validate_prices(self.p.drop(columns=['SPY']),full=False)

if __name__=='__main__': unittest.main()
