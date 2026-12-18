"""Donor-lapse risk: label construction, time-based backtest and scoring.

Definition used throughout: a donor who gave at least once in the
``lookback_days`` before a cutoff date has *lapsed* if they make no gift in the
``horizon_days`` after it.

The model is always evaluated on a later period than it was trained on
(a temporal backtest), because that is how it will be used: trained on the past,
applied to the future.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from .features import MODEL_FEATURES, donor_features

MODELS = ("rules", "logistic", "gbm")
MIN_ROWS = 200
MIN_PER_CLASS = 30


@dataclass
class LapseResult:
    """Outcome of :func:`backtest_and_score`."""

    model_name: str
    requested_model: str
    metrics: dict
    calibration: pd.DataFrame
    scores: pd.DataFrame
    explanation: pd.DataFrame
    notes: list = field(default_factory=list)


def build_labeled_set(
    gifts: pd.DataFrame, cutoff, horizon_days: int = 365, lookback_days: int = 730
) -> pd.DataFrame:
    """Features at ``cutoff`` plus a ``lapsed`` label from the following horizon."""
    cutoff = pd.Timestamp(cutoff).normalize()
    feats = donor_features(gifts, cutoff)
    feats = feats[feats["recency_days"] <= lookback_days].copy()
    future = gifts[
        (gifts["gift_date"] > cutoff)
        & (gifts["gift_date"] <= cutoff + pd.Timedelta(days=horizon_days))
    ]
    gave_again = feats.index.isin(future["donor_id"].unique())
    feats["lapsed"] = (~gave_again).astype(int)
    return feats


def _rules_score(X: pd.DataFrame) -> np.ndarray:
    """Transparent score: high recency and low frequency mean higher risk."""
    r = X["recency_days"].rank(pct=True)
    f = 1 - X["frequency"].rank(pct=True)
    return (0.7 * r + 0.3 * f).to_numpy()


def _make_model(name: str, random_state: int):
    if name == "logistic":
        return make_pipeline(
            FunctionTransformer(np.log1p, feature_names_out="one-to-one"),
            StandardScaler(),
            LogisticRegression(max_iter=1000),
        )
    if name == "gbm":
        return HistGradientBoostingClassifier(
            max_depth=3, learning_rate=0.05, max_iter=300, random_state=random_state
        )
    raise ValueError(f"Unknown model {name!r}; choose from {MODELS}.")


def _calibration_table(y: np.ndarray, p: np.ndarray, bins: int = 10) -> pd.DataFrame:
    df = pd.DataFrame({"y": y, "p": p})
    df["bin"] = pd.qcut(df["p"].rank(method="first"), q=min(bins, len(df)), labels=False) + 1
    tab = df.groupby("bin").agg(donors=("y", "size"), mean_predicted=("p", "mean"), observed_rate=("y", "mean"))
    tab.index.name = "risk_decile"
    return tab.reset_index()


def _enough_data(labeled: pd.DataFrame) -> bool:
    counts = labeled["lapsed"].value_counts()
    return (
        len(labeled) >= MIN_ROWS
        and counts.get(0, 0) >= MIN_PER_CLASS
        and counts.get(1, 0) >= MIN_PER_CLASS
    )


def backtest_and_score(
    gifts: pd.DataFrame,
    as_of,
    model: str = "logistic",
    horizon_days: int = 365,
    lookback_days: int = 730,
    random_state: int = 0,
) -> LapseResult:
    """Backtest a lapse model on past periods, then score donors as of ``as_of``.

    Train on cutoff ``as_of - 2*horizon`` (labels from the next horizon), test on
    cutoff ``as_of - horizon``, then refit on the test period and score current
    donors at ``as_of``. Falls back to the transparent ``rules`` score when there
    is too little history for a statistical model.
    """
    if model not in MODELS:
        raise ValueError(f"Unknown model {model!r}; choose from {MODELS}.")
    as_of = pd.Timestamp(as_of).normalize()
    notes = []
    h = pd.Timedelta(days=horizon_days)

    train = test = None
    try:
        train = build_labeled_set(gifts, as_of - 2 * h, horizon_days, lookback_days)
        test = build_labeled_set(gifts, as_of - h, horizon_days, lookback_days)
    except ValueError:
        notes.append("Not enough history for a backtest (needs about two horizons of gifts before the as-of date).")

    current = donor_features(gifts, as_of)
    current = current[current["recency_days"] <= lookback_days]

    used = model
    if model != "rules" and (train is None or not _enough_data(train) or not _enough_data(test)):
        used = "rules"
        msg = (
            f"Too little data for the '{model}' model (needs at least {MIN_ROWS} donors and "
            f"{MIN_PER_CLASS} in each outcome per period); used the transparent rules score instead."
        )
        notes.append(msg)
        warnings.warn(msg, stacklevel=2)

    metrics, calibration = {}, pd.DataFrame()
    explanation = pd.DataFrame(columns=["feature", "weight"])

    if test is not None and len(test) and test["lapsed"].nunique() == 2:
        Xtr, ytr = train[MODEL_FEATURES], train["lapsed"].to_numpy()
        Xte, yte = test[MODEL_FEATURES], test["lapsed"].to_numpy()
        if used == "rules":
            p_test = _rules_score(Xte)
        else:
            est = _make_model(used, random_state).fit(Xtr, ytr)
            p_test = est.predict_proba(Xte)[:, 1]
        metrics = {
            "test_cutoff": str((as_of - h).date()),
            "test_donors": int(len(yte)),
            "observed_lapse_rate": round(float(yte.mean()), 3),
            "auc": round(float(roc_auc_score(yte, p_test)), 3),
        }
        if used != "rules":
            metrics["brier_score"] = round(float(brier_score_loss(yte, p_test)), 4)
        calibration = _calibration_table(yte, p_test)

    # Final model: fit on the most recent labeled period, score current donors.
    if used == "rules":
        risk = _rules_score(current[MODEL_FEATURES])
        explanation = pd.DataFrame(
            {"feature": ["recency_days (percentile)", "frequency (percentile, inverted)"], "weight": [0.7, 0.3]}
        )
        notes.append("Rules scores are relative ranks (0-1), not probabilities.")
    else:
        est = _make_model(used, random_state).fit(test[MODEL_FEATURES], test["lapsed"].to_numpy())
        risk = est.predict_proba(current[MODEL_FEATURES])[:, 1]
        if used == "logistic":
            coefs = est[-1].coef_[0]
            explanation = (
                pd.DataFrame({"feature": MODEL_FEATURES, "weight": np.round(coefs, 3)})
                .assign(abs_w=lambda d: d["weight"].abs())
                .sort_values("abs_w", ascending=False)
                .drop(columns="abs_w")
                .reset_index(drop=True)
            )
            notes.append("Logistic weights are on log-scaled, standardized features; positive means higher lapse risk.")

    scores = pd.DataFrame({"lapse_risk": np.round(risk, 4)}, index=current.index)
    scores.index.name = "donor_id"
    return LapseResult(
        model_name=used,
        requested_model=model,
        metrics=metrics,
        calibration=calibration,
        scores=scores,
        explanation=explanation,
        notes=notes,
    )
