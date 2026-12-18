"""Synthetic gift data for testing and demonstration.

The generator creates donors of four illustrative giving styles (one-time,
occasional, annual and monthly) with simple yearly continuation probabilities.
It contains no real people or real gifts, and its patterns are assumptions for
testing the code, not estimates of real donor behavior.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

DONOR_TYPES = {
    #            share  yearly continue  mean gift
    "one_time":  (0.45, 0.00, 50.0),
    "occasional": (0.25, 0.45, 75.0),
    "annual":    (0.20, 0.70, 150.0),
    "monthly":   (0.10, 0.85, 25.0),
}
CHANNELS = ("online", "check", "event")


def generate_gifts(
    n_donors: int = 2000,
    start: str = "2019-01-01",
    end: str = "2025-12-31",
    seed: int = 7,
) -> pd.DataFrame:
    """Generate a synthetic gift table.

    Returns columns ``donor_id``, ``gift_date``, ``amount``, ``channel``.
    The same seed always gives the same data.
    """
    rng = np.random.default_rng(seed)
    start_ts, end_ts = pd.Timestamp(start), pd.Timestamp(end)
    span_days = (end_ts - start_ts).days
    if span_days < 400:
        raise ValueError("Use a period of at least about 13 months.")

    names = list(DONOR_TYPES)
    shares = np.array([DONOR_TYPES[t][0] for t in names])
    types = rng.choice(names, size=n_donors, p=shares / shares.sum())

    rows = []
    for i, dtype in enumerate(types):
        _, p_continue, mean_gift = DONOR_TYPES[dtype]
        donor_id = f"D{i + 1:05d}"
        first = start_ts + pd.Timedelta(days=int(rng.integers(0, span_days - 30)))

        # Number of active years: 1 + geometric continuation.
        years = 1
        while rng.random() < p_continue and years < 10:
            years += 1
        active_end = min(first + pd.DateOffset(years=years), end_ts)

        dates = [first]
        if dtype == "monthly":
            d = first
            while True:
                d = d + pd.DateOffset(months=1)
                if d > active_end:
                    break
                if rng.random() < 0.9:
                    dates.append(d)
        elif dtype == "annual":
            for y in range(1, years):
                jitter = int(rng.integers(-20, 21))
                d = first + pd.DateOffset(years=y) + pd.Timedelta(days=jitter)
                if d <= active_end:
                    dates.append(d)
        elif dtype == "occasional":
            for y in range(years):
                for _ in range(int(rng.poisson(1.3))):
                    d = first + pd.Timedelta(days=int(365 * y + rng.integers(1, 365)))
                    if d <= active_end:
                        dates.append(d)

        base = rng.lognormal(mean=np.log(mean_gift), sigma=0.5)
        for d in dates:
            if d > end_ts:
                continue
            amount = max(5.0, round(base * rng.lognormal(0.0, 0.25), 2))
            rows.append((donor_id, d.normalize(), amount, rng.choice(CHANNELS)))

    df = pd.DataFrame(rows, columns=["donor_id", "gift_date", "amount", "channel"])
    return df.sort_values(["gift_date", "donor_id"]).reset_index(drop=True)
