# Cross-Asset QIS Index Research

**Systematic Investment Strategies · Portfolio Construction · Risk Analytics**

Research question: how do trend signals, risk parity and volatility targeting alter the return and risk profile of a diversified cross-asset portfolio after trading costs?

## Research dashboard

[**Open interactive dashboard**](https://cyp55555.github.io/qis-cross-asset-research/) · [Performance metrics](docs/metrics.csv) · [Stress tests](docs/stress.csv) · [Parameter sensitivity](docs/robustness.csv) · [Data provenance](docs/data-source.txt)

Historical data: 2,766 common trading sessions, 2 January 2015 – 31 December 2025; investment starts after the 200-session warm-up.

![Five systematic strategy index levels](docs/performance.png)

### Historical comparison — full investment period

| Strategy | Annualised return | Annualised volatility | Sharpe | Maximum drawdown |
|---|---:|---:|---:|---:|
| Equal Weight | 6.98% | 7.08% | 0.99 | -16.35% |
| Cross-Asset Momentum | 6.19% | 7.74% | 0.81 | -15.93% |
| Risk Parity | 4.53% | 3.80% | 1.19 | -10.18% |
| Volatility Targeting | 6.23% | 6.83% | 0.92 | -16.35% |
| Adaptive Multi-Asset QIS | 4.72% | 5.46% | 0.87 | -7.85% |

**Findings:** Risk Parity achieved the highest historical Sharpe; the adaptive strategy had the smallest full-period drawdown, at the expense of return and Sharpe versus equal weight. The benchmark delivered the highest annualised return. All results are net of modelled transaction costs and use zero cash yield and a zero risk-free rate.

![Adaptive portfolio allocation](docs/allocation.png)

[Verified build and eight passing tests](https://github.com/cyp55555/qis-cross-asset-research/actions/runs/48150183352)

## Strategy universe

| Strategy | Construction |
|---|---|
| Equal Weight | Eight equally weighted ETFs; benchmark |
| Cross-Asset Momentum | Equal weight among assets with positive 63-session momentum |
| Risk Parity | Equal risk contribution using regularised 63-session covariance |
| Volatility Targeting | Equal-weight allocation scaled down to 10% ex-ante volatility |
| Adaptive Multi-Asset QIS | Momentum filter + risk parity + 10%/7% regime-dependent volatility objective |

**Market universe:** SPY, EFA, IEF, LQD, HYG, GLD, DBC, UUP — equities, government bonds, investment-grade/high-yield credit, gold, commodities and USD exposure.

**Data:** Yahoo Finance adjusted closes via yfinance, January 2015 to December 2025, USD. The pipeline requires complete historical coverage, positive finite prices, common trading dates and missing-data checks; it fails explicitly if data cannot be retrieved. No raw vendor price files are included.

## Research workflow

1. Download and validate historical adjusted prices.
2. Calculate cumulative momentum and regularised covariance using information available at signal time.
3. Construct five transparent rule-based index portfolios.
4. Execute at the next available close after month-end, then earn returns from the following session.
5. Deduct 5 bps per dollar of risky notional traded; account for weight drift and residual cash.
6. Compare net index levels (base 100), CAGR, volatility, Sharpe, maximum drawdown and daily historical 95% VaR.
7. Analyse COVID-19, Q4 2018 and 2022 stress windows; compare chronological holdout 2023–2025 and momentum/cost sensitivity.

## Reproduce

```bash
pip install -r requirements.txt
python -m unittest discover -s tests -v
python research.py
# Or supply licensed adjusted prices: date index + eight ticker columns
python research.py --csv prices.csv
```

[Research engine](research.py) · [Dashboard generator](dashboard.py) · [Tests](tests/test_research.py) · [Build status](https://github.com/cyp55555/qis-cross-asset-research/actions)

The report is generated only after successful market-data validation. Open the generated `docs/index.html` in a browser.

## Methodology and limitations

Risk parity solves x_i (Σx)_i = 1/n and normalises x. Covariance uses 10% diagonal shrinkage. Volatility scaling is min(1, target / estimated volatility). Adaptive QIS reduces its 10% target to 7% below the SPY 200-session moving average. No shorting or leverage. Cash earns zero; Sharpe uses zero risk-free rate. The backtest is retrospective: a chronological holdout does not prove prospective validity. ETF selection, corporate-action revisions, fixed costs, market impact, capacity, taxes and FX hedging are limitations. No confidential data or production index claim. Review the data provider's terms before reproducing or distributing data.
