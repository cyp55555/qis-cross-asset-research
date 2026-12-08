"""Cross-asset systematic index research using adjusted historical ETF prices."""
from pathlib import Path
import argparse, time
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parent
UNIVERSE={'SPY':'US equities','EFA':'Developed ex-US equities','IEF':'US Treasury bonds','LQD':'Investment-grade credit','HYG':'High-yield credit','GLD':'Gold','DBC':'Commodities','UUP':'US dollar'}
ASSETS=list(UNIVERSE)
START='2015-01-01'; END='2026-01-01'; HOLDOUT='2023-01-01'
STRATEGIES=['Equal Weight','Cross-Asset Momentum','Risk Parity','Volatility Targeting','Adaptive Multi-Asset QIS']

def validate_prices(p, full=True):
    p=p.copy(); p.index=pd.to_datetime(p.index).tz_localize(None); p=p.sort_index()
    if p.index.has_duplicates or not set(ASSETS).issubset(p.columns): raise ValueError('Unique dates and all eight assets are required')
    p=p.loc[:,ASSETS].apply(pd.to_numeric,errors='raise')
    missing=p.isna().sum().to_dict()
    if any(v>max(5,.01*len(p)) for v in missing.values()): raise ValueError(f'Excess missing prices: {missing}')
    p=p.dropna()
    if len(p)<250 or not np.isfinite(p.values).all() or (p<=0).any().any(): raise ValueError('Invalid or insufficient adjusted prices')
    if full and (len(p)<2500 or p.index[0]>pd.Timestamp('2015-01-09') or p.index[-1]<pd.Timestamp('2025-12-29')): raise ValueError('Incomplete 2015–2025 history')
    if (p.pct_change().abs()>0.50).any().any(): raise ValueError('Price jump above 50%; investigate source data')
    return p

def market_prices():
    import yfinance as yf
    error=None
    for attempt in range(3):
        try:
            raw=yf.download(ASSETS,start=START,end=END,auto_adjust=True,repair=True,threads=False,progress=False,timeout=30)
            p=validate_prices(raw['Close'])
            print('Source: Yahoo Finance adjusted close; rows:',len(p),'start:',p.index[0],'end:',p.index[-1],flush=True)
            return p
        except Exception as e:
            error=e; print(f'Download attempt {attempt+1}: {e}',flush=True)
            if attempt<2: time.sleep(8*(attempt+1))
    raise RuntimeError('Historical market data unavailable; supply a licensed adjusted-price CSV. No alternative fabricated results are generated.') from error

def regular_cov(r):
    cov=r.cov().to_numpy()*252
    return .9*cov+.1*np.diag(np.diag(cov))+np.eye(len(cov))*1e-8

def risk_parity(cov):
    # Solve x_i (Sigma x)_i = b_i by cyclic coordinate descent;
    # normalising x preserves equal percentage risk contributions.
    n=len(cov); b=1/n
    x=np.sqrt(b/np.diag(cov))
    for _ in range(1000):
        old=x.copy()
        for i in range(n):
            a=cov[i,i]; c=cov[i]@x-a*x[i]
            x[i]=2*b/(c+np.sqrt(c*c+4*a*b))
        if np.max(np.abs(x-old))<1e-10: break
    rc=x*(cov@x); rc/=rc.sum()
    if np.max(np.abs(rc-b))>1e-5: raise ValueError('Risk parity convergence failure')
    return x/x.sum()

def scale_risk(w,cov,target):
    risk=np.sqrt(max(0,float(w@cov@w)))
    return w*min(1,target/risk) if risk>0 else w.copy()

def targets(p,strategy,lookback=63,target_vol=.10):
    if strategy not in STRATEGIES: raise ValueError('Unknown strategy')
    r=p.pct_change(); mom=p.pct_change(lookback); sma=p.SPY.rolling(200).mean(); out={}
    for t in p.groupby(p.index.to_period('M')).tail(1).index:
        i=p.index.get_loc(t)
        if i<max(200,lookback,63) or i+1>=len(p): continue
        n=len(ASSETS); eq=np.ones(n)/n
        cov=regular_cov(r.loc[:t].tail(63))
        positive=(mom.loc[t].to_numpy()>0)
        if strategy=='Equal Weight': w=eq
        elif strategy=='Cross-Asset Momentum':
            w=positive.astype(float); w/=max(1,w.sum())
        elif strategy=='Risk Parity': w=risk_parity(cov)
        elif strategy=='Volatility Targeting': w=scale_risk(eq,cov,target_vol)
        else:
            w=np.zeros(n)
            if positive.any():
                w[positive]=risk_parity(cov[np.ix_(positive,positive)])
                regime=target_vol if p.SPY.loc[t]>=sma.loc[t] else .7*target_vol
                w=scale_risk(w,cov,regime)
        # Month-end information, trade at following available close.
        out[p.index[i+1]]=w
    return pd.DataFrame.from_dict(out,orient='index',columns=ASSETS)

def backtest(p,strategy,lookback=63,target_vol=.10,cost_bps=5):
    tar=targets(p,strategy,lookback,target_vol)
    if tar.empty: raise ValueError('No trading dates after warm-up')
    w=np.zeros(len(ASSETS)); rows=[]; weights=[]
    for t,rr in p.pct_change().fillna(0).iterrows():
        rr=rr.to_numpy(); gross=float(w@rr); drift=w*(1+rr)/(1+gross)
        trade=0.
        if t in tar.index:
            new=tar.loc[t].to_numpy(); trade=float(np.abs(new-drift).sum()); w=new
        else: w=drift
        cost=trade*cost_bps/10000
        rows.append((gross,(1+gross)*(1-cost)-1,trade,cost)); weights.append(w.copy())
    out=pd.DataFrame(rows,index=p.index,columns=['gross','net','turnover','cost']).loc[tar.index.min():]
    out['nav']=100*(1+out.net).cumprod(); out['drawdown']=out.nav/out.nav.cummax().clip(lower=100)-1
    return out,pd.DataFrame(weights,index=p.index,columns=ASSETS).loc[out.index]

def metrics(r):
    s=r.dropna()
    if len(s)<2: raise ValueError('Not enough observations for metrics')
    nav=(1+s).cumprod(); sd=s.std()*np.sqrt(252)
    return {'CAGR':float(nav.iloc[-1]**(252/len(s))-1),'Volatility':float(sd),'Sharpe':float(s.mean()*252/sd) if sd else 0.,'Max drawdown':float((nav/nav.cummax().clip(lower=1)-1).min()),'VaR 95%':float(-s.quantile(.05))}

def run(p):
    portfolios={}; weights={}; records=[]
    for name in STRATEGIES:
        s,w=backtest(p,name); portfolios[name]=s; weights[name]=w
        for period,returns in [('Full period',s.net),('2023–2025 holdout',s.loc[HOLDOUT:,'net'])]:
            records.append({'Period':period,'Strategy':name,**metrics(returns)})
    robust=[]
    for lb in [42,63,126]:
        for c in [0,5,15,30]:
            s,_=backtest(p,STRATEGIES[-1],lookback=lb,cost_bps=c)
            robust.append({'Lookback':lb,'Cost (bps)':c,**metrics(s.loc[HOLDOUT:,'net'])})
    stresses=[]
    for label,a,b in [('2018 sell-off','2018-10-01','2018-12-31'),('COVID-19 sell-off','2020-02-19','2020-03-23'),('2022 rates shock','2022-01-01','2022-12-31')]:
        for name,s in portfolios.items():
            ret=s.loc[a:b,'net']; stresses.append({'Window':label,'Strategy':name,'Return':(1+ret).prod()-1,'Drawdown':metrics(ret)['Max drawdown']})
    return portfolios,weights,pd.DataFrame(records),pd.DataFrame(robust),pd.DataFrame(stresses)

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--csv',help='Licensed historical adjusted prices with date index and eight ticker columns'); args=ap.parse_args()
    p=validate_prices(pd.read_csv(args.csv,index_col=0,parse_dates=True)) if args.csv else market_prices()
    from dashboard import build
    build(p,'User-supplied historical adjusted prices' if args.csv else 'Yahoo Finance | dividend- and split-adjusted daily ETF closes via yfinance')
