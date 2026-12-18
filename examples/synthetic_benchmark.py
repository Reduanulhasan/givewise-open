"""Reproduce the synthetic benchmark reported in the GiveWise Open methods paper.

Runs the temporal backtest for the rules, logistic and gbm models on five
synthetic datasets (seeds 1-5, 2,000 donors each, as-of date 2025-12-31) and
prints the mean, standard deviation, minimum and maximum of each metric.

    python examples/synthetic_benchmark.py

Results describe synthetic data only and say nothing about real-world accuracy.
"""

import warnings

import pandas as pd

from givewise import backtest_and_score, generate_gifts

warnings.filterwarnings("ignore")

rows = []
for seed in [1, 2, 3, 4, 5]:
    gifts = generate_gifts(n_donors=2000, seed=seed)
    for model in ["rules", "logistic", "gbm"]:
        res = backtest_and_score(gifts, "2025-12-31", model=model)
        rows.append(
            {
                "seed": seed,
                "model": res.model_name,
                "auc": res.metrics["auc"],
                "brier": res.metrics.get("brier_score"),
                "test_donors": res.metrics["test_donors"],
                "lapse_rate": res.metrics["observed_lapse_rate"],
            }
        )

df = pd.DataFrame(rows)
summary = df.groupby("model")[["auc", "brier", "test_donors", "lapse_rate"]].agg(["mean", "std", "min", "max"])
print(summary.round(3).to_string())
