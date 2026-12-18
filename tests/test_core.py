import warnings

import numpy as np
import pandas as pd
import pytest

from givewise import (
    backtest_and_score,
    donor_features,
    generate_gifts,
    keep_minimum_columns,
    load_gifts,
    pseudonymize_ids,
    rfm_segments,
    run_analysis,
)
from givewise.cli import main


@pytest.fixture(scope="module")
def gifts():
    return generate_gifts(n_donors=1500, seed=11)


def test_synthetic_is_deterministic_and_valid(gifts):
    again = generate_gifts(n_donors=1500, seed=11)
    pd.testing.assert_frame_equal(gifts, again)
    assert (gifts["amount"] > 0).all()
    assert gifts["gift_date"].max() <= pd.Timestamp("2025-12-31")
    assert gifts["donor_id"].nunique() == 1500


def test_load_gifts_maps_columns_and_drops_bad_rows():
    raw = pd.DataFrame(
        {
            "Constituent ID": ["A", "A", "B", "C", ""],
            "Gift Date": ["2024-01-05", "2024-06-01", "not a date", "2024-03-03", "2024-03-03"],
            "Gift Amount": [50, -50, 20, 30, 10],
            "Email": ["a@x.org"] * 5,
        }
    )
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        df = load_gifts(
            raw, column_map={"Constituent ID": "donor_id", "Gift Date": "gift_date", "Gift Amount": "amount"}
        )
    assert list(df.columns) == ["donor_id", "gift_date", "amount"]
    assert len(df) == 2  # refund, bad date and empty id removed
    messages = " ".join(str(w.message) for w in caught)
    assert "personal information" in messages


def test_load_gifts_requires_columns():
    with pytest.raises(ValueError, match="Missing required"):
        load_gifts(pd.DataFrame({"id": [1], "date": ["2024-01-01"]}))


def test_features_on_hand_made_example():
    g = load_gifts(
        pd.DataFrame(
            {
                "donor_id": ["A", "A", "A", "B"],
                "gift_date": ["2023-01-10", "2024-01-10", "2024-07-10", "2022-12-01"],
                "amount": [100, 50, 50, 20],
            }
        )
    )
    f = donor_features(g, "2024-12-31")
    a = f.loc["A"]
    assert a["frequency"] == 3
    assert a["monetary_total"] == 200
    assert a["recency_days"] == (pd.Timestamp("2024-12-31") - pd.Timestamp("2024-07-10")).days
    assert a["gifts_last_12m"] == 2 and a["amount_last_12m"] == 100
    assert a["gifts_prev_12m"] == 1 and a["amount_prev_12m"] == 100
    assert f.loc["B", "gifts_last_12m"] == 0
    # Gifts after the cutoff are ignored.
    early = donor_features(g, "2023-01-01")
    assert "B" in early.index
    assert "A" not in early.index


def test_segments_have_valid_scores(gifts):
    f = donor_features(gifts, "2025-12-31")
    s = rfm_segments(f)
    for col in ("r_score", "f_score", "m_score"):
        assert s[col].between(1, 5).all()
    assert s["segment"].notna().all()


def test_lapse_model_beats_chance_on_synthetic(gifts):
    res = backtest_and_score(gifts, "2025-12-31", model="logistic")
    assert res.model_name == "logistic"
    assert res.metrics["auc"] > 0.7
    assert res.scores["lapse_risk"].between(0, 1).all()
    assert len(res.calibration) == 10


def test_small_data_falls_back_to_rules():
    small = generate_gifts(n_donors=60, seed=3)
    with pytest.warns(UserWarning, match="rules"):
        res = backtest_and_score(small, "2025-12-31", model="gbm")
    assert res.model_name == "rules"
    assert res.scores["lapse_risk"].between(0, 1).all()


def test_pseudonymize_is_stable_with_salt(gifts):
    a, salt = pseudonymize_ids(gifts.head(20), salt="test-salt")
    b, _ = pseudonymize_ids(gifts.head(20), salt="test-salt")
    c, _ = pseudonymize_ids(gifts.head(20), salt="other")
    assert (a["donor_id"] == b["donor_id"]).all()
    assert (a["donor_id"] != c["donor_id"]).all()
    assert not a["donor_id"].isin(gifts["donor_id"]).any()


def test_keep_minimum_columns_drops_extras():
    df = pd.DataFrame({"donor_id": [1], "gift_date": ["2024-01-01"], "amount": [5], "name": ["X"]})
    assert list(keep_minimum_columns(df).columns) == ["donor_id", "gift_date", "amount"]


def test_full_pipeline_outputs(gifts):
    result = run_analysis(gifts, as_of="2025-12-31", org_name="Test Org")
    pr = result["priorities"]
    assert pr["priority_score"].is_monotonic_decreasing
    assert "[DRAFT" in result["drafts"]
    assert "Test Org" in result["drafts"]


def test_cli_end_to_end(tmp_path):
    data = tmp_path / "gifts.csv"
    out = tmp_path / "results"
    assert main(["synth", "--donors", "800", "--out", str(data)]) == 0
    assert main(["analyze", "--gifts", str(data), "--out", str(out)]) == 0
    for name in ("summary.md", "priority_list.csv", "drafts.md", "lapse_scores.csv", "run_metadata.json"):
        assert (out / name).exists(), name
