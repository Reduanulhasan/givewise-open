"""End-to-end analysis: features, segments, lapse risk, timing, priorities, drafts."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import pandas as pd

from . import __version__
from .features import donor_features
from .lapse import backtest_and_score
from .outreach import draft_messages, priority_list
from .report import build_summary
from .segments import rfm_segments
from .timing import giving_calendar, outreach_windows


def run_analysis(
    gifts: pd.DataFrame,
    as_of=None,
    model: str = "logistic",
    horizon_days: int = 365,
    lookback_days: int = 730,
    org_name: str = "our organization",
    top_n: Optional[int] = None,
    random_state: int = 0,
) -> dict:
    """Run the full analysis on a validated gift table (see :func:`givewise.load_gifts`).

    ``as_of`` defaults to the latest gift date in the data.
    """
    as_of = pd.Timestamp(as_of).normalize() if as_of is not None else gifts["gift_date"].max().normalize()
    lapse = backtest_and_score(gifts, as_of, model, horizon_days, lookback_days, random_state)
    feats = donor_features(gifts, as_of).loc[lapse.scores.index]
    segs = rfm_segments(feats)
    windows = outreach_windows(feats, as_of)
    priorities = priority_list(feats, lapse.scores, segs, windows, top_n=top_n, as_of=as_of)
    return {
        "as_of": str(as_of.date()),
        "gifts": gifts,
        "features": feats,
        "segments": segs,
        "lapse": lapse,
        "calendar": giving_calendar(gifts),
        "windows": windows,
        "priorities": priorities,
        "drafts": draft_messages(priorities, org_name=org_name),
        "params": {
            "model": model,
            "horizon_days": horizon_days,
            "lookback_days": lookback_days,
            "random_state": random_state,
        },
    }


def write_outputs(result: dict, out_dir) -> Path:
    """Write CSV, Markdown and JSON outputs of :func:`run_analysis` to ``out_dir``."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    result["features"].to_csv(out / "features.csv")
    result["segments"].to_csv(out / "segments.csv")
    result["lapse"].scores.to_csv(out / "lapse_scores.csv")
    result["priorities"].drop(columns=["action_key"]).to_csv(out / "priority_list.csv")
    result["calendar"].to_csv(out / "giving_calendar.csv", index=False)
    if not result["lapse"].calibration.empty:
        result["lapse"].calibration.to_csv(out / "backtest_calibration.csv", index=False)
    (out / "drafts.md").write_text(result["drafts"], encoding="utf-8")
    (out / "summary.md").write_text(build_summary(result), encoding="utf-8")

    gifts = result["gifts"]
    fingerprint = hashlib.sha256(
        pd.util.hash_pandas_object(gifts[["donor_id", "gift_date", "amount"]], index=False).values.tobytes()
    ).hexdigest()
    meta = {
        "givewise_version": __version__,
        "run_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "as_of": result["as_of"],
        "parameters": result["params"],
        "model_used": result["lapse"].model_name,
        "metrics": result["lapse"].metrics,
        "notes": result["lapse"].notes,
        "data_fingerprint_sha256": fingerprint,
        "n_gifts": int(len(gifts)),
        "n_donors": int(gifts["donor_id"].nunique()),
    }
    (out / "run_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return out
