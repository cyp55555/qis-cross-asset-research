"""Build the interactive, self-contained research dashboard."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.offline import plot,get_plotlyjs
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from research import run,ASSETS,HOLDOUT,ROOT

BLUE='#123b60'; TEAL='#007f83'; GOLD='#b77921'; GREY='#69798a'; PALETTE=[BLUE,TEAL,GOLD,'#765c9c','#7a8995']

def line(series,ytitle):
    fig=go.Figure()
    for i,(name,s) in enumerate(series.items()):
        fig.add_scatter(x=s.index,y=s.values,name=name,line=dict(color=PALETTE[i%len(PALETTE)],width=1.8))
    fig.update_yaxes(title=ytitle)
    return fig

def build(p,source):
    s,b,w,mom,vol,rob,ms=run(p)
    docs=ROOT/'docs'; docs.mkdir(exist_ok=True)
    hold=pd.Timestamp(HOLDOUT)
    def chart(fig):
        fig.update_layout(template='plotly_white',height=340,margin=dict(l=65,r=25,t=18,b=48),font=dict(family='Arial',size=12,color='#17324a'),legend=dict(orientation='h',y=1.08,x=0),hovermode='x unified')
        return plot(fig,include_plotlyjs=False,output_type='div',config={'displaylogo':False,'responsive':True})
    wealth=line({'QIS prototype':s.nav/s.nav.iloc[0],'Equal-weight benchmark':b.nav/b.nav.iloc[0]},'Growth of $1')
    wealth.add_vline(x=hold.timestamp()*1000,line_dash='dash',line_color=GREY)
    draw=line({'QIS prototype':s.drawdown*100,'Equal-weight benchmark':b.drawdown*100},'Drawdown (%)')
    mm=mom.loc[s.index].resample('ME').last()*100
    heat=go.Figure(go.Heatmap(x=mm.index,y=ASSETS,z=mm.T.values,colorscale='RdBu',reversescale=True,zmid=0,colorbar=dict(title='%')))
    alloc=go.Figure(); ww=w.resample('ME').last()
    for i,a in enumerate(ASSETS):
        alloc.add_scatter(x=ww.index,y=ww[a]*100,stackgroup='one',name=a,line=dict(color=PALETTE[i],width=.5))
    alloc.add_scatter(x=ww.index,y=(1-ww.sum(axis=1))*100,stackgroup='one',name='Cash',line=dict(color='#cbd5df',width=.5))
    alloc.update_yaxes(title='Allocation (%)',range=[0,100.1])
    risk=line({'QIS realised vol':s.net.rolling(63).std()*np.sqrt(252)*100,'Benchmark realised vol':b.net.rolling(63).std()*np.sqrt(252)*100},'Annualised vol (%)')
    risk.add_hline(y=10,line_dash='dash',line_color=GOLD)
    rr=rob.pivot(index='Lookback',columns='Cost (bps)',values='Sharpe')
    robust=go.Figure(go.Heatmap(x=[str(i) for i in rr.columns],y=[str(i) for i in rr.index],z=rr.values,colorscale='RdBu',zmid=0,colorbar=dict(title='Sharpe')))
    robust.update_xaxes(title='Cost per dollar traded (bps)'); robust.update_yaxes(title='Momentum window (days)')
    turns=line({'Monthly traded notional':s.turnover.resample('ME').sum()*100},'% NAV traded')
    sections=[
      ('01','Universe & inputs','Five liquid ETF proxies: SPY (US equities), EFA (developed ex-US equities), IEF (US Treasury bonds), GLD (gold), DBC (commodities). Daily adjusted prices are required for historical mode.',line({a:p[a]/p[a].iloc[0]*100 for a in ASSETS},'Indexed price (100)')),
      ('02','Signal construction','63-session cumulative momentum. Positive signals qualify; negative signals are excluded. The heatmap shows the signal observed at month-end.',heat),
      ('03','Portfolio & volatility control','Eligible assets are weighted inversely to 21-day volatility, then scaled down if estimated 63-day covariance-based annualised risk exceeds 10%. No leverage or short positions; cash earns zero.',alloc),
      ('04','Backtest & benchmark','Month-end signals use only available data. Orders execute the next session at close; new weights earn returns from the following session. A 5 bp cost per dollar traded is deducted. The equal-weight benchmark uses identical execution and cost rules. Dashed line = holdout start.',wealth),
      ('05','Risk & implementation','Drawdown measures loss from a previous peak. A volatility target is ex ante, not a guarantee or realised-risk cap.',draw),
      ('06','Realised volatility','Rolling 63-session annualised standard deviation of daily net returns. Dashed line: 10% target.',risk),
      ('07','Turnover & costs','Monthly total absolute change in asset weights (cash excluded). Costs are based on drifted holdings before rebalancing.',turns),
      ('08','Robustness & holdout','Fixed base specification: 63 sessions, 5 bps. Grid: 2023–2025 Sharpe for pre-specified alternative windows and costs. Do not select the best cell retrospectively. Simulated holdout is a mechanics check only.',robust)]
    def fmt(k,v): return f'{v:.2f}' if k=='Sharpe' else f'{v*100:.2f}%'
    cards=''.join(f'<div class="metric"><small>{k}</small><strong>{fmt(k,v)}</strong></div>' for k,v in ms['Holdout strategy'].items())
    table='<table><thead><tr><th>Period / portfolio</th>'+''.join(f'<th>{k}</th>' for k in ms['Strategy'])+'</tr></thead><tbody>'+''.join('<tr><th>'+n+'</th>'+''.join(f'<td>{fmt(k,v)}</td>' for k,v in m.items())+'</tr>' for n,m in ms.items())+'</tbody></table>'
    body=''.join(f'<section><div class="num">{n} / RESEARCH WORKFLOW</div><h2>{title}</h2><p>{desc}</p>{chart(fig)}</section>' for n,title,desc,fig in sections)
    css='''*{box-sizing:border-box}body{margin:0;background:#f3f6f9;color:#142d44;font:15px/1.6 Arial,sans-serif}main{max-width:1120px;margin:auto;padding:32px 22px 70px}header{background:#102f4b;color:white;padding:38px;border-radius:12px}h1{font-size:clamp(28px,5vw,42px);line-height:1.15;margin:10px 0}h2{font-size:22px;margin:6px 0}p{margin:8px 0 16px}.eyebrow,.num{font-size:11px;letter-spacing:1.5px;font-weight:bold}.num{color:#007f83}.notice{border-left:4px solid #b77921;background:#fff3dc;padding:14px 18px;margin:20px 0;color:#633e13;font-weight:bold}.metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:10px}.metric,section{background:white;border:1px solid #dfe7ef;border-radius:10px;padding:20px}.metric small{display:block;color:#64788b;font-size:12px}.metric strong{font-size:24px}section{margin-top:18px}table{width:100%;border-collapse:collapse;font-size:13px}td,th{padding:9px;text-align:right;border-bottom:1px solid #dfe7ef}th:first-child{text-align:left}.scroll{overflow-x:auto}footer{color:#64788b;margin-top:24px}'''
    html=f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Cross-Asset QIS Research Lab</title><style>{css}</style><script>{get_plotlyjs()}</script></head><body><main><header><div class="eyebrow">QUANTITATIVE INVESTMENT STRATEGIES / AI-ASSISTED RESEARCH PROTOTYPE</div><h1>Cross-Asset QIS Research Lab</h1><p>Trend signals → risk-controlled allocation → executable backtest → robustness</p></header><div class="notice">{source}</div><h2>Holdout snapshot · 2023–2025</h2><div class="metrics">{cards}</div><section><h2>Strategy vs benchmark</h2><div class="scroll">{table}</div><p>Sharpe uses zero risk-free rate; VaR is historical 5th-percentile daily loss; cash earns zero. All returns are after modelled costs.</p></section>{body}<footer>Educational prototype. No recommendation or live performance claim. ETFs are proxies, not tradable index rules; taxes, bid–ask variation, market impact and capacity are omitted.</footer></main></body></html>'
    (docs/'index.html').write_text(html,encoding='utf-8')
    rob.to_csv(docs/'robustness.csv',index=False)
    pd.DataFrame(ms).T.to_csv(docs/'metrics.csv')
    fig,ax=plt.subplots(figsize=(11,4.2))
    ax.plot(s.index,s.nav/s.nav.iloc[0],label='QIS prototype',color=BLUE)
    ax.plot(b.index,b.nav/b.nav.iloc[0],label='Equal-weight benchmark',color=GREY)
    ax.axvline(hold,color=GOLD,ls='--',label='Holdout start')
    ax.set_title('Net wealth | '+source.split(' — ')[0],loc='left',fontweight='bold')
    ax.set_ylabel('Growth of $1'); ax.grid(alpha=.2); ax.legend(frameon=False,ncol=3)
    fig.tight_layout(); fig.savefig(docs/'performance.png',dpi=150); plt.close(fig)
    fig,ax=plt.subplots(figsize=(10,3.8))
    ax.stackplot(ww.index,*[ww[a].values*100 for a in ASSETS],(1-ww.sum(axis=1))*100,labels=ASSETS+['Cash'],colors=PALETTE+['#cbd5df'])
    ax.set_ylim(0,100); ax.set_ylabel('Allocation (%)')
    ax.set_title('Monthly allocation | '+source.split(' — ')[0],loc='left',fontweight='bold')
    ax.legend(ncol=6,loc='upper center',bbox_to_anchor=(.5,-.13),frameon=False)
    fig.tight_layout(); fig.savefig(docs/'allocation.png',dpi=150); plt.close(fig)
    print(pd.DataFrame(ms).T.round(4)); print('Dashboard:',docs/'index.html')
