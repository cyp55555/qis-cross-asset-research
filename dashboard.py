"""Generate a self-contained research dashboard and derived research outputs."""
import html
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.offline import plot,get_plotlyjs
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from research import run,ASSETS,UNIVERSE,HOLDOUT,ROOT,STRATEGIES

PALETTE=['#8091a2','#287ab5','#936ab1','#d89b37','#008578']
DESCRIPTIONS=[
('Equal Weight','Monthly equal-weight exposure to all eight ETFs; benchmark.'),
('Cross-Asset Momentum','Positive 63-session cumulative momentum; equal-weight eligible assets.'),
('Risk Parity','Equal ex-ante risk contributions using a 63-session covariance matrix with 10% diagonal shrinkage.'),
('Volatility Targeting','Equal-weight basket scaled down to a 10% annualised ex-ante volatility objective.'),
('Adaptive Multi-Asset QIS','Positive-momentum filter, equal-risk allocation, and volatility objective of 10% or 7% when SPY is below its 200-session moving average.')]
def line(series,y):
    f=go.Figure()
    for i,(name,s) in enumerate(series.items()):
        f.add_scatter(x=s.index,y=s.values,name=name,line=dict(color=PALETTE[i%len(PALETTE)],width=2 if i==4 else 1.5))
    f.update_yaxes(title=y); return f

def build(p,source):
    ports,weights,metrics,rob,stress=run(p); docs=ROOT/'docs'; docs.mkdir(exist_ok=True)
    adaptive=STRATEGIES[-1]; latest=weights[adaptive].iloc[-1]
    hold=metrics[metrics.Period=='2023–2025 holdout'].set_index('Strategy')
    def fig_html(f):
        f.update_layout(template='plotly_white',height=365,margin=dict(l=65,r=25,t=30,b=55),font=dict(family='Arial',size=12,color='#20364b'),legend=dict(orientation='h',y=1.15,x=0),hovermode='x unified')
        return plot(f,include_plotlyjs=False,output_type='div',config={'displaylogo':False,'responsive':True})
    nav=line({n:s.nav for n,s in ports.items()},'Index level (base 100)')
    nav.add_vline(x=pd.Timestamp(HOLDOUT).timestamp()*1000,line_dash='dash',line_color='#8494a2')
    dd=line({n:s.drawdown*100 for n,s in ports.items()},'Drawdown (%)')
    v=line({n:s.net.rolling(63).std()*np.sqrt(252)*100 for n,s in ports.items()},'Annualised volatility (%)')
    v.add_hline(y=10,line_dash='dash',line_color='#d89b37')
    w=weights[adaptive].resample('ME').last(); alloc=go.Figure()
    assetcolors=['#143b58','#4d8bad','#8fbad1','#497c81','#9eafba','#c8a05a','#986b42','#9978ab']
    for i,a in enumerate(ASSETS): alloc.add_scatter(x=w.index,y=100*w[a],name=a,stackgroup='one',line=dict(color=assetcolors[i],width=.5))
    alloc.add_scatter(x=w.index,y=(1-w.sum(axis=1))*100,name='Cash',stackgroup='one',line=dict(color='#d7e0e8',width=.5))
    alloc.update_yaxes(title='Allocation (%)',range=[0,100.1])
    mom=p.pct_change(63).resample('ME').last()
    sign=go.Figure(go.Heatmap(x=mom.index,y=ASSETS,z=np.sign(mom.T.values),zmin=-1,zmax=1,colorscale=[[0,'#ba655c'],[.5,'#e5e9ef'],[1,'#008578']],colorbar=dict(tickvals=[-1,0,1],ticktext=['Negative','Flat','Positive'])))
    turnover=line({n:s.turnover.resample('YE').sum()*100 for n,s in ports.items()},'Annual traded notional (% NAV)')
    sf=go.Figure()
    for i,n in enumerate(STRATEGIES):
        ss=stress[stress.Strategy==n]; sf.add_bar(x=ss.Window,y=ss.Return*100,name=n,marker_color=PALETTE[i])
    sf.update_layout(barmode='group'); sf.update_yaxes(title='Period return (%)')
    pivot=rob.pivot(index='Lookback',columns='Cost (bps)',values='Sharpe')
    rf=go.Figure(go.Heatmap(x=list(map(str,pivot.columns)),y=list(map(str,pivot.index)),z=pivot.values,colorscale='RdBu',zmid=0,colorbar=dict(title='Sharpe')))
    rf.update_xaxes(title='Trading cost (bps)'); rf.update_yaxes(title='Momentum window (sessions)')
    sections=[
    ('01','Market universe and strategy rules','Eight liquid US-listed ETF proxies, in USD. All strategies use the same common trading dates, monthly rebalancing and execution assumptions.',None),
    ('02','Momentum signals','Green = positive 63-session return; red = negative. Only information available at month-end enters the signal.',sign),
    ('03','Index construction and performance','Net index levels start at 100 before first execution. Signals are observed at month-end, executed at the next available close, and earn returns from the following session. Dashed line: chronological holdout begins in 2023.',nav),
    ('04','Dynamic allocation','Adaptive portfolio: the positive-momentum universe is allocated by equal risk contribution, then scaled to the regime-dependent volatility target. Residual exposure is cash.',alloc),
    ('05','Drawdown and risk','Loss relative to the preceding high-water mark, including initial index level.',dd),
    ('06','Volatility control','63-session realised net-return volatility, annualised by √252. The 10% target is ex ante and does not guarantee a realised cap.',v),
    ('07','Execution and trading costs','Absolute change in risky asset weights after drift, before trading. Base cost: five basis points per dollar traded. No leverage or short selling; cash earns zero.',turnover),
    ('08','Historical stress windows','Cumulative net returns in Q4 2018, the initial COVID-19 sell-off and the 2022 rate-hiking period. Windows are descriptive and not selected to optimise the strategy.',sf),
    ('09','Robustness and parameter sensitivity','Adaptive QIS holdout Sharpe across three lookbacks and four cost assumptions; base rules remain fixed. This is a retrospective chronological holdout, not independently verified prospective performance.',rf)]
    def fnum(k,v): return f'{v:.2f}' if k=='Sharpe' else f'{100*v:.2f}%'
    cols=['CAGR','Volatility','Sharpe','Max drawdown','VaR 95%']
    def table(frame):
        return '<div class="scroll"><table><thead><tr><th>Strategy</th>'+''.join(f'<th>{k}</th>' for k in cols)+'</tr></thead><tbody>'+''.join('<tr><th>'+html.escape(n)+'</th>'+''.join(f'<td>{fnum(k,row[k])}</td>' for k in cols)+'</tr>' for n,row in frame.iterrows())+'</tbody></table></div>'
    cards=''.join(f'<div class="metric"><small>{k}</small><strong>{fnum(k,hold.loc[adaptive,k])}</strong></div>' for k in cols[:4])
    rules=''.join(f'<div class="rule"><b>{i+1:02d} · {n}</b><p>{d}</p></div>' for i,(n,d) in enumerate(DESCRIPTIONS))
    assets=' · '.join(f'<b>{a}</b> {html.escape(d)}' for a,d in UNIVERSE.items())
    body=''.join(f'<section><div class="num">{n} / RESEARCH WORKFLOW</div><h2>{title}</h2><p>{desc}</p>{("<div class=rules>"+rules+"</div><p>"+assets+"</p>") if f is None else fig_html(f)}</section>' for n,title,desc,f in sections)
    css='''*{box-sizing:border-box}body{margin:0;background:#f4f6f9;color:#142d44;font:15px/1.6 Arial,sans-serif}main{max-width:1180px;margin:auto;padding:30px 22px 65px}header{background:#102f4b;color:white;padding:36px;border-radius:10px}header a{color:#d7e7f2}h1{font-size:clamp(28px,5vw,43px);line-height:1.15;margin:9px 0}h2{font-size:23px;margin:6px 0}p{margin:7px 0 15px}.eyebrow,.num{font-size:11px;letter-spacing:1.5px;font-weight:bold}.num{color:#007f83}.source{border-left:3px solid #007f83;background:#e8f1f3;padding:14px 18px;margin:20px 0}.metrics,.rules{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}.metric,.rule,section{background:white;border:1px solid #dfe7ef;border-radius:8px;padding:20px}.metric small{display:block;color:#64788b;font-size:12px}.metric strong{font-size:25px}section{margin-top:18px}table{width:100%;border-collapse:collapse;font-size:13px}td,th{padding:10px;text-align:right;border-bottom:1px solid #dfe7ef}th:first-child{text-align:left}.scroll{overflow-x:auto}footer{color:#64788b;margin-top:24px}.rule p{font-size:13px;margin:8px 0 0}.rule{padding:14px;background:#f6f8fa}'''
    doc=f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Cross-Asset QIS Index Research</title><style>{css}</style><script>{get_plotlyjs()}</script></head><body><main><header><div class="eyebrow">QUANTITATIVE INVESTMENT STRATEGIES / RESEARCH</div><h1>Cross-Asset QIS Index Research</h1><p>Five systematic strategies · Eight asset proxies · Risk-controlled index construction</p><a href="https://github.com/cyp55555/qis-cross-asset-research">Source code & methodology</a></header><div class="source"><b>Historical data:</b> {html.escape(source)}<br>{p.index[0].date()} to {p.index[-1].date()} · {len(p):,} common trading sessions · USD · Costs: 5 bps</div><h2>Adaptive QIS | 2023–2025 holdout</h2><div class="metrics">{cards}</div><section><h2>Five-strategy comparison</h2><h3>Chronological holdout · 2023–2025</h3>{table(hold)}<h3>Full investment period</h3>{table(metrics[metrics.Period=="Full period"].set_index("Strategy"))}<p>Annualised geometric return (CAGR), annualised standard deviation, Sharpe using zero risk-free rate, peak-to-trough maximum drawdown and daily historical 95% VaR (loss). Net of assumed trading costs.</p></section>{body}<footer>Historical backtests are not live returns. ETF proxy selection, adjusted-price data revisions, zero cash yield, fixed trading costs, market impact, taxes and capacity limit interpretation. No raw vendor price files are distributed. Research only.</footer></main></body></html>'
    (docs/'index.html').write_text(doc,encoding='utf-8')
    metrics.to_csv(docs/'metrics.csv',index=False); rob.to_csv(docs/'robustness.csv',index=False); stress.to_csv(docs/'stress.csv',index=False)
    (docs/'data-source.txt').write_text(f'{source}\nFirst date: {p.index[0].date()}\nLast date: {p.index[-1].date()}\nCommon trading sessions: {len(p)}\nAssets: {", ".join(ASSETS)}\n')
    fig,ax=plt.subplots(figsize=(11,4.4))
    for i,(n,s) in enumerate(ports.items()): ax.plot(s.index,s.nav,label=n,color=PALETTE[i],lw=2 if n==adaptive else 1.2)
    ax.axvline(pd.Timestamp(HOLDOUT),color='#8798a6',ls='--'); ax.set_title('Five systematic strategies | historical net index levels',loc='left',fontweight='bold'); ax.set_ylabel('Index level'); ax.grid(alpha=.2); ax.legend(frameon=False,ncol=2,fontsize=8)
    fig.tight_layout(); fig.savefig(docs/'performance.png',dpi=150); plt.close(fig)
    fig,ax=plt.subplots(figsize=(11,4))
    ax.stackplot(w.index,*[w[a].values*100 for a in ASSETS],(1-w.sum(axis=1))*100,labels=ASSETS+['Cash'],colors=assetcolors+['#d7e0e8'])
    ax.set_ylim(0,100); ax.set_ylabel('Allocation (%)'); ax.set_title('Adaptive QIS | monthly asset allocation',loc='left',fontweight='bold'); ax.legend(ncol=5,loc='upper center',bbox_to_anchor=(.5,-.13),frameon=False,fontsize=8)
    fig.tight_layout(); fig.savefig(docs/'allocation.png',dpi=150); plt.close(fig)
    print(metrics.to_string(index=False),flush=True); print('Wrote',docs/'index.html',flush=True)
