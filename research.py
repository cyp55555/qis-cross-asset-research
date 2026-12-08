"""Reproducible cross-asset allocation prototype. Demo inputs are simulated, not market data."""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd

ASSETS = ['SPY','EFA','IEF','GLD','DBC']
START, END, HOLDOUT = '2015-01-01','2025-12-31','2023-01-01'
ROOT = Path(__file__).resolve().parent

def demo_prices():
    rng=np.random.default_rng(42)
    idx=pd.bdate_range(START,END)
    corr=np.array([[1,.75,-.15,.10,.35],[.75,1,-.10,.15,.4],[-.15,-.10,1,.20,-.15],[.10,.15,.20,1,.2],[.35,.4,-.15,.2,1]])
    vol=np.array([.18,.19,.075,.16,.22]); mu=np.array([.075,.06,.025,.04,.035])
    z=rng.multivariate_normal(np.zeros(5),corr,size=len(idx))
    logret=mu/252+z*vol/np.sqrt(252)
    # Deliberately artificial stress periods for testing the mechanics.
    for a,b,shock,scale in [('2018-09-01','2018-12-31',[-.0009,-.001,.00025,.0002,-.0008],1.3),('2020-02-15','2020-04-15',[-.004,-.003,.0002,.0002,-.004],2.1),('2022-01-01','2022-10-31',[-.0008,-.0009,-.00065,.0001,.001],1.4)]:
        mask=(idx>=a)&(idx<=b); logret[mask]=logret[mask]*scale+np.array(shock)
    return pd.DataFrame(100*np.exp(np.cumsum(logret,axis=0)),index=idx,columns=ASSETS)

def market_prices():
    import yfinance as yf
    raw=yf.download(ASSETS,start=START,end='2026-01-01',auto_adjust=True,progress=False)
    return validate_prices(raw['Close'].reindex(columns=ASSETS))

def validate_prices(p):
    p=p.copy().sort_index(); p.index=pd.to_datetime(p.index).tz_localize(None)
    if p.index.has_duplicates or not set(ASSETS).issubset(p.columns): raise ValueError('Unique dates and all five assets required')
    p=p[ASSETS].dropna()
    if len(p)<300 or not np.isfinite(p.values).all() or (p<=0).any().any(): raise ValueError('Invalid or insufficient adjusted prices')
    return p

def signals(p,lookback=63):
    return p.pct_change(lookback),p.pct_change().rolling(21).std()*np.sqrt(252)

def targets(p,lookback=63,target_vol=.10,benchmark=False):
    r=p.pct_change(); mom,vol=signals(p,lookback); out={}
    dates=p.groupby(p.index.to_period('M')).tail(1).index
    for t in dates:
        loc=p.index.get_loc(t)
        if loc<max(lookback,63) or loc+1>=len(p): continue
        if benchmark: w=np.repeat(1/len(ASSETS),len(ASSETS))
        else:
            score=(mom.loc[t]>0).astype(float)/vol.loc[t].clip(lower=.01)
            w=(score/score.sum()).fillna(0).to_numpy() if score.sum()>0 else np.zeros(len(ASSETS))
            cov=r.loc[:t].tail(63).cov().to_numpy()*252
            exante=np.sqrt(max(0,float(w@cov@w)))
            if exante>0: w*=min(1,target_vol/exante)
        out[p.index[loc+1]]=w
    return pd.DataFrame.from_dict(out,orient='index',columns=ASSETS)

def backtest(p,lookback=63,target_vol=.10,cost_bps=5,benchmark=False):
    tar=targets(p,lookback,target_vol,benchmark); rets=p.pct_change().fillna(0)
    w=np.zeros(len(ASSETS)); rows=[]; weights=[]
    for t,rr in rets.iterrows():
        rr=rr.to_numpy(); gross=float(w@rr); drift=w*(1+rr)/(1+gross)
        trade=0.
        if t in tar.index:
            new=tar.loc[t].to_numpy(); trade=float(np.abs(new-drift).sum()); w=new
        else: w=drift
        cost=trade*cost_bps/10000
        net=(1+gross)*(1-cost)-1
        rows.append((gross,net,trade,cost)); weights.append(w.copy())
    out=pd.DataFrame(rows,index=p.index,columns=['gross','net','turnover','cost'])
    out['nav']=(1+out.net).cumprod(); out['drawdown']=out.nav/out.nav.cummax()-1
    return out,pd.DataFrame(weights,index=p.index,columns=ASSETS)

def metrics(r):
    s=r.dropna(); n=len(s); nav=(1+s).cumprod(); sd=s.std()*np.sqrt(252)
    return {'CAGR':float(nav.iloc[-1]**(252/n)-1),'Volatility':float(sd),'Sharpe':float(s.mean()*252/sd) if sd else 0.,'Max drawdown':float((nav/nav.cummax().clip(lower=1)-1).min()),'VaR 95% (daily loss)':float(-s.quantile(.05))}

def run(p):
    p=validate_prices(p); s,w=backtest(p); b,_=backtest(p,benchmark=True)
    first=targets(p).index.min(); s=s.loc[first:]; b=b.loc[first:]; w=w.loc[first:]; mom,vol=signals(p)
    hold=s.index>=HOLDOUT
    robust=[]
    for lb in [42,63,126]:
        for c in [0,5,15,30]:
            a,_=backtest(p,lookback=lb,cost_bps=c)
            robust.append({'Lookback':lb,'Cost (bps)':c,**metrics(a.loc[HOLDOUT:,'net'])})
    return s,b,w,mom,vol,pd.DataFrame(robust),{'Strategy':metrics(s.net),'Benchmark':metrics(b.net),'Holdout strategy':metrics(s.net[hold]),'Holdout benchmark':metrics(b.net[hold])}

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--market',action='store_true'); ap.add_argument('--csv'); args=ap.parse_args()
    if args.market and args.csv: ap.error('Use only one source')
    p=market_prices() if args.market else validate_prices(pd.read_csv(args.csv,index_col=0,parse_dates=True)) if args.csv else demo_prices()
    from dashboard import build
    build(p,'Yahoo Finance adjusted closes (downloaded at run time)' if args.market else 'User-supplied CSV — provenance to be verified' if args.csv else 'SIMULATED DATA — mechanics demonstration, not historical investment performance')
