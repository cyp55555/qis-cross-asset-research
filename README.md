# Cross-Asset QIS Research Lab

**Systematic Investment Strategies | Portfolio Construction | Risk Analytics**

**Research question:** Can transparent cross-asset momentum and volatility-controlled allocation reduce risk relative to a diversified equal-weight benchmark, after trading costs?

**Status:** AI-assisted research prototype. The deterministic demonstration uses seeded simulated data, not actual ETF returns. A real-market download mode is included but has not been validated. No confidential employer data is used.

## Start here — reviewer guide

[Interactive dashboard (download HTML and open locally)](docs/index.html) · [Research outputs](docs) · [Source code](research.py) · [Verified automated build](https://github.com/cyp55555/qis-cross-asset-research/actions/runs/48147955408)

The two charts below show the deterministic simulated-data demo. The full interactive dashboard explains eight research stages.

![Simulated-data cumulative performance and benchmark](docs/performance.png)

![Simulated-data dynamic allocation](docs/allocation.png)

## Research at a glance

1. **Universe:** SPY (US equities), EFA (developed ex-US equities), IEF (US Treasury bonds), GLD (gold), DBC (commodities).
2. **Signal:** 63-session cumulative momentum; positive signals qualify.
3. **Portfolio construction:** inverse 21-session realised volatility weighting.
4. **Risk control:** 63-session covariance estimate; target annualised volatility 10%, capped exposure 100%, residual cash.
5. **Execution:** month-end signal, next available close execution, then earn returns from the following session.
6. **Costs:** 5 bps per dollar of risky asset notional traded.
7. **Evaluation:** CAGR, annualised volatility, Sharpe (zero risk-free rate), maximum drawdown, daily historical 95% VaR; monthly equal-weight benchmark with identical execution assumptions.
8. **Robustness:** fixed specification, 2023–2025 holdout, sensitivity grid of 42/63/126-day momentum windows and 0/5/15/30 bps costs.

## Results at a glance — simulated holdout, 2023–2025

| Metric | QIS prototype | Equal-weight benchmark |
|---|---:|---:|
| CAGR | 10.72% | 15.02% |
| Annualised volatility | 8.68% | 10.77% |
| Sharpe ratio | 1.22 | 1.35 |
| Maximum drawdown | -9.15% | -11.16% |
| Daily 95% VaR | 0.87% | 1.07% |

**Interpretation:** the model reduces volatility and drawdown in the simulated holdout, but gives up return and Sharpe. This is not evidence of live investment performance.

[Full metrics](docs/metrics.csv) · [Parameter and cost sensitivity](docs/robustness.csv) · [Python research engine](research.py) · [Dashboard source](dashboard.py) · [Unit tests](tests/test_research.py)

The [automated build](https://github.com/cyp55555/qis-cross-asset-research/actions) successfully ran all eight unit tests and generated the eight-chart HTML dashboard and static preview charts. Download [docs/index.html](docs/index.html) and open it locally, or enable GitHub Pages from the `main` branch, `/docs` folder.

## Methodology

Momentum = P(t)/P(t-L) - 1. Eligible scores = 1/max(realised volatility, 1%). Normalise scores to sum to one or hold cash if none qualify. Estimate annualised portfolio volatility as sqrt(w' Σ w), then scale risky weights by min(1, 0.10 / risk). No leverage or short positions; cash earns zero.

Old holdings earn each session's return before rebalancing; cost = cost_rate × sum(abs(target - drifted weights)). Net return = (1 + gross return) × (1 - cost) - 1. The benchmark is rebalanced monthly under identical assumptions.

## Reproduce the research

```bash
python -m pip install -r requirements.txt
python research.py
python research.py --market
python research.py --csv prices.csv
python -m unittest discover -s tests -v
```

Open the generated `docs/index.html` in a browser. CSV input requires a date column followed by SPY,EFA,IEF,GLD,DBC adjusted prices. Market mode requires internet access and data-quality checks.

## Limitations

Simulated stress periods are not historical crises. Results do not establish investable performance. No market impact, variable spreads, cash yield, financing, taxes, capacity or FX hedging. ETF selection and common-date alignment can introduce bias. Validate with independently sourced real data, risk-matched benchmarks and walk-forward analysis before drawing conclusions. This educational prototype is not an investment recommendation or a production index.
