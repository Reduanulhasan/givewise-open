# Methods and limitations

## Definitions

- **As-of date**: the date the analysis describes. Defaults to the latest gift in the data.
- **Recent donor**: gave at least once in the `lookback_days` (default 730) before a cutoff date.
- **Lapsed**: a recent donor who makes no gift in the `horizon_days` (default 365) after the cutoff.

## Features (per donor, using only gifts on or before the cutoff)

Recency (days since last gift), tenure (days since first gift), number of gifts, mean and largest gift, gifts and amount in the last 12 months and the 12 months before, number of distinct calendar years with a gift, median days between gifts (tenure for single-gift donors), and most common giving month.

## Lapse-risk models

| Model | When to use | Notes |
| --- | --- | --- |
| `logistic` (default) | Most organizations | Log-scaled, standardized features; weights are reported so staff can see what drives the score. |
| `gbm` | Larger datasets | Histogram gradient boosting, depth 3. Often ranks slightly better; harder to explain. |
| `rules` | Small datasets | 0.7 × recency percentile + 0.3 × inverted frequency percentile. A rank, not a probability. |

GiveWise falls back to `rules` when either backtest period has fewer than 200 recent donors or fewer than 30 donors in either outcome.

## Temporal backtest

With as-of date *T* and horizon *h*:

1. Train on donors recent at *T − 2h*, labeled by whether they gave in (*T − 2h*, *T − h*].
2. Test on donors recent at *T − h*, labeled by (*T − h*, *T*]. Report AUC, Brier score and calibration by decile.
3. Refit on the test period and score donors recent at *T*.

This mirrors real use: a model built on the past, applied to the future.

## Segments

RFM scores are percentile ranks within the organization (1 = lowest, 5 = highest; recency is inverted so recent donors score high). Segments are simple, readable rules applied in order: New donor, Champion, Loyal, High-value slipping, At risk, Promising, Hibernating, Needs attention.

## Priority score

`lapse_risk × log(1 + amount given in the last 24 months)`. It favors donors who are both at risk and recently engaged. It is a starting point for staff judgment.

## Known limitations

- **Synthetic validation only (v0.1).** The synthetic generator encodes assumptions; good results on it do not show real-world performance.
- **Organization-specific.** Scores learn from one organization's history and do not transfer between organizations.
- **Shifts over time.** Changes in campaigns, the economy or tax rules can make past patterns less predictive. Re-run and re-check the backtest regularly.
- **No causal claims.** A high score does not mean outreach will change the outcome. Measuring that requires a planned comparison (see the evaluation protocol template).
- **Fairness.** GiveWise uses giving history only, no demographics. Patterns in giving history can still reflect differences between groups; review results with that in mind.
- **Data quality.** Duplicate donor records, missing recurring gifts or merged households distort results.
