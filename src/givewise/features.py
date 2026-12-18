"""Per-donor features computed as of a cutoff date."""

from __future__ import annotations

import numpy as np
import pandas as pd

MODEL_FEATURES = [
    "recency_days",
    "tenure_days",
    "frequency",
    "monetary_mean",
    "max_gift",
    "gifts_last_12m",
    "amount_last_12m",
    "gifts_prev_12m",
    "amount_prev_12m",
    "distinct_years_given",
    "gift_interval_median_days",
]


def donor_features(gifts: pd.DataFrame, as_of) -> pd.DataFrame:
    """Compute one row of features per donor using only gifts on or before ``as_of``.

    Columns: first_gift_date, last_gift_date, recency_days, tenure_days,
    frequency, monetary_total, monetary_mean, max_gift, gifts_last_12m,
    amount_last_12m, gifts_prev_12m, amount_prev_12m, distinct_years_given,
    gift_interval_median_days, typical_month.
    """
    as_of = pd.Timestamp(as_of).normalize()
    g = gifts[gifts["gift_date"] <= as_of]
    if g.empty:
        raise ValueError(f"No gifts on or before {as_of.date()}.")

    last12_start = as_of - pd.Timedelta(days=365)
    prev12_start = as_of - pd.Timedelta(days=730)

    grp = g.groupby("donor_id")
    out = pd.DataFrame(
        {
            "first_gift_date": grp["gift_date"].min(),
            "last_gift_date": grp["gift_date"].max(),
            "frequency": grp.size(),
            "monetary_total": grp["amount"].sum(),
            "monetary_mean": grp["amount"].mean(),
            "max_gift": grp["amount"].max(),
            "distinct_years_given": grp["gift_date"].apply(lambda s: s.dt.year.nunique()),
        }
    )
    out["recency_days"] = (as_of - out["last_gift_date"]).dt.days
    out["tenure_days"] = (as_of - out["first_gift_date"]).dt.days

    in_last = g[g["gift_date"] > last12_start].groupby("donor_id")["amount"]
    in_prev = g[(g["gift_date"] > prev12_start) & (g["gift_date"] <= last12_start)].groupby("donor_id")["amount"]
    out["gifts_last_12m"] = in_last.size().reindex(out.index, fill_value=0)
    out["amount_last_12m"] = in_last.sum().reindex(out.index, fill_value=0.0)
    out["gifts_prev_12m"] = in_prev.size().reindex(out.index, fill_value=0)
    out["amount_prev_12m"] = in_prev.sum().reindex(out.index, fill_value=0.0)

    def _median_interval(s: pd.Series) -> float:
        d = s.sort_values().diff().dt.days.dropna()
        return float(d.median()) if len(d) else np.nan

    intervals = grp["gift_date"].apply(_median_interval)
    # Single-gift donors have no interval; use their tenure as a conservative stand-in.
    out["gift_interval_median_days"] = intervals.fillna(out["tenure_days"]).astype(float)

    out["typical_month"] = grp["gift_date"].apply(lambda s: int(s.dt.month.mode().iloc[0]))

    cols = [
        "first_gift_date", "last_gift_date", "recency_days", "tenure_days", "frequency",
        "monetary_total", "monetary_mean", "max_gift", "gifts_last_12m", "amount_last_12m",
        "gifts_prev_12m", "amount_prev_12m", "distinct_years_given",
        "gift_interval_median_days", "typical_month",
    ]
    out = out[cols]
    money = ["monetary_total", "monetary_mean", "max_gift", "amount_last_12m", "amount_prev_12m"]
    out[money] = out[money].round(2)
    out.index.name = "donor_id"
    return out
