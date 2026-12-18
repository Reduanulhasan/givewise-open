"""Plain-language Markdown summary of an analysis run."""

from __future__ import annotations

import pandas as pd

from . import __version__


def _md_table(df: pd.DataFrame, max_rows: int = 20) -> str:
    df = df.head(max_rows)
    header = "| " + " | ".join(str(c) for c in df.columns) + " |"
    sep = "| " + " | ".join("---" for _ in df.columns) + " |"
    rows = ["| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join([header, sep] + rows)


def build_summary(result: dict) -> str:
    """Build the summary.md text from :func:`givewise.pipeline.run_analysis` output."""
    gifts = result["gifts"]
    lapse = result["lapse"]
    seg_counts = (
        result["segments"]["segment"].value_counts().rename_axis("segment").reset_index(name="donors")
    )
    lines = [
        f"# GiveWise Open summary (v{__version__})",
        "",
        "> Research preview. Results are decision support for trained staff, not decisions. "
        "Check them against what your team knows before acting.",
        "",
        "## Data",
        "",
        f"- Analysis date (as of): {result['as_of']}",
        f"- Gifts: {len(gifts):,} from {gifts['donor_id'].nunique():,} donors",
        f"- Period: {gifts['gift_date'].min().date()} to {gifts['gift_date'].max().date()}",
        f"- Donors scored (gave in the lookback window): {len(lapse.scores):,}",
        "",
        "## Lapse-risk model",
        "",
        f"- Model used: **{lapse.model_name}** (requested: {lapse.requested_model})",
    ]
    if lapse.metrics:
        m = lapse.metrics
        lines += [
            f"- Backtest period starting {m['test_cutoff']}: {m['test_donors']:,} donors, "
            f"observed lapse rate {m['observed_lapse_rate']:.1%}",
            f"- AUC: {m['auc']} (0.5 = no better than chance; 1.0 = perfect ranking)",
        ]
        if "brier_score" in m:
            lines.append(f"- Brier score: {m['brier_score']} (lower is better)")
        lines += ["", "Calibration by risk decile (backtest):", "", _md_table(lapse.calibration.round(3)), ""]
    for note in lapse.notes:
        lines.append(f"- Note: {note}")
    if not lapse.explanation.empty:
        lines += ["", "What drives the score:", "", _md_table(lapse.explanation)]
    lines += [
        "",
        "## Segments",
        "",
        _md_table(seg_counts),
        "",
        "## Giving calendar",
        "",
        _md_table(result["calendar"][["month_name", "gifts", "donors", "share_of_gifts"]]),
        "",
        "## Limits",
        "",
        "- Scores reflect patterns in this organization's past gifts only. They can be wrong for "
        "individual donors and should never be used to exclude anyone from services or contact.",
        "- Small or incomplete data make scores less reliable; the backtest above shows how well the "
        "score ranked donors in a past period.",
        "- Outreach drafts must be reviewed and approved by staff. GiveWise sends nothing.",
        "",
    ]
    return "\n".join(lines)
