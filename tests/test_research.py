import unittest
import numpy as np
import pandas as pd
from research import demo_prices,targets,backtest,metrics,validate_prices

class ResearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.p=demo_prices()
    def test_long_only_no_leverage(self):
        t=targets(self.p); self.assertTrue((t.values>=0).all()); self.assertTrue((t.sum(axis=1)<=1+1e-10).all())
    def test_future_data_invariance(self):
        cutoff=pd.Timestamp('2021-06-15'); full=targets(self.p); partial=targets(self.p.loc[:cutoff]); pd.testing.assert_frame_equal(full.loc[partial.index],partial,check_freq=False)
    def test_execution_lag(self):
        t=targets(self.p); month_end=self.p.groupby(self.p.index.to_period('M')).tail(1).index
        self.assertTrue(all(self.p.index[self.p.index.get_loc(d)-1] in month_end for d in t.index))
    def test_first_trade_no_same_day_return(self):
        s,_=backtest(self.p); first=s.index[s.turnover.gt(0)][0]; self.assertAlmostEqual(s.loc[first,'gross'],0.); self.assertAlmostEqual(s.loc[first,'net'],-s.loc[first,'cost'])
    def test_cost_accounting(self):
        s,_=backtest(self.p); np.testing.assert_allclose(s.net,(1+s.gross)*(1-s.cost)-1); np.testing.assert_allclose(s.cost,s.turnover*5/10000)
    def test_cost_drag(self):
        a,_=backtest(self.p,cost_bps=0); b,_=backtest(self.p,cost_bps=30); self.assertGreater(a.nav.iloc[-1],b.nav.iloc[-1])
    def test_valid_metrics(self):
        s,_=backtest(self.p); m=metrics(s.net); self.assertTrue(all(np.isfinite(v) for v in m.values())); self.assertLessEqual(m['Max drawdown'],0)
    def test_bad_input_rejected(self):
        with self.assertRaises(ValueError): validate_prices(self.p.drop(columns=['SPY']))

if __name__=='__main__': unittest.main()
