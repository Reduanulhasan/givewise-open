"""Recency-frequency-monetary (RFM) scoring and plain-language segments."""

from __future__ import annotations

import numpy as np
import pandas as pd

SEGMENT_ORDER = [
    "New donor",
    "Champion",
    "Loyal",
    "High-value, slipping",
    "At risk",
    "Promising",
    "Hibernating",
    "Needs attention",
]


def _score(values: pd.Series, higher_is_better: bool = True) -> pd.Series:
    """Score 1-5 by percentile rank. Works for small samples and ties."""
    pct = values.rank(method="average", pct=True)
    if not higher_is_better:
        pct = 1 - pct + (1 / len(values))
    return np.clip(np.ceil(pct * 5), 1, 5).astype(int)


def rfm_segments(features: pd.DataFrame, new_donor_days: int = 180) -> pd.DataFrame:
    """Add R, F and M scores (1-5) and a segment label to donor features.

    Segments are simple rules meant for staff to read and question. They are
    descriptive, not predictions.
    """
    f = features
    out = pd.DataFrame(index=f.index)
    out["r_score"] = _score(f["recency_days"], higher_is_better=False)
    out["f_score"] = _score(f["frequency"])
    out["m_score"] = _score(f["monetary_total"])

    r, fr, m = out["r_score"], out["f_score"], out["m_score"]
    conditions = [
        (f["tenure_days"] <= new_donor_days) & (f["frequency"] == 1),
        (r >= 4) & (fr >= 4) & (m >= 4),
        (r >= 3) & (fr >= 4),
        (r <= 2) & (m >= 4),
        (r <= 2) & (fr >= 3),
        (r >= 4) & (fr <= 2),
        (r <= 2) & (fr <= 2),
    ]
    out["segment"] = np.select(conditions, SEGMENT_ORDER[:-1], default=SEGMENT_ORDER[-1])
    return out
