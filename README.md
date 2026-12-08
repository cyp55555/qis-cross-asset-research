# Cross-Asset QIS Research Lab

**Systematic Investment Strategies | Portfolio Construction | Risk Analytics**

**Research question:** Can transparent cross-asset momentum and volatility-controlled allocation reduce risk relative to a diversified equal-weight benchmark, after trading costs?

**Status:** AI-assisted research prototype. The deterministic demonstration uses seeded simulated data, not actual ETF returns. A real-market download mode is included but has not been validated. No confidential employer data is used.

## Research at a glance

1. **Universe:** SPY (US equities), EFA (developed ex-US equities), IEF (US Treasury bonds), GLD (gold), DBC (commodities).
2. **Signal:** 63-session cumulative momentum; positive signals qualify.
3. **Portfolio construction:** inverse 21-session realised volatility weighting.
4. **Risk control:** 63-session covariance estimate; target annualised volatility 10%, capped exposure 100%, residual cash.
5. **Execution:** month-end signal, next available close execution, then earn returns from the following session.
6. **Costs:** 5 bps per dollar of risky asset notional traded.
7. **Evaluation:** CAGR, annualised volatility, Sharpe (zero risk-free rate), maximum drawdown, daily historical 95% VaR; monthly equal-weight benchmark with identical execution assumptions.
8. **Robustness:** fixed specification, 2023–2025 holdout, sensitivity grid of 42/63/126-day momentum windows and 0/5/15/30 bps costs.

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
