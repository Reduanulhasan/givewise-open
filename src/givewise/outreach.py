"""Prioritized outreach lists and message drafts for staff review.

Nothing here contacts donors. Every output is a suggestion for trained staff to
check, edit or discard. See docs/responsible-use.md.
"""

from __future__ import annotations

from typing import Mapping, Optional

import numpy as np
import pandas as pd

ACTIONS = {
    "personal": "Personal call or handwritten note from a leader",
    "impact": "Thank-you with a specific impact update",
    "second_gift": "Welcome and invitation to give a second time",
    "reactivate": "Warm re-engagement note (no ask, or a soft ask)",
    "steward": "Routine thank-you and newsletter",
}

DEFAULT_TEMPLATES = {
    "personal": (
        "Dear {salutation},\n\nI wanted to thank you personally for standing with {org} over the years. "
        "Because of supporters like you, {impact_example}. I would love to share what is coming next "
        "and hear what matters most to you.\n\nWith gratitude,\n{signer}"
    ),
    "impact": (
        "Dear {salutation},\n\nThank you for your support of {org}. Here is one thing your giving made "
        "possible: {impact_example}. We are grateful to have you with us.\n\nWarmly,\n{signer}"
    ),
    "second_gift": (
        "Dear {salutation},\n\nWelcome to the {org} community, and thank you for your first gift. "
        "{impact_example}. If you would like to keep that going, you can give again here: {link}.\n\n"
        "Thank you,\n{signer}"
    ),
    "reactivate": (
        "Dear {salutation},\n\nIt has been a while, and we wanted to say thank you again for supporting "
        "{org}. Since we last heard from you, {impact_example}. We would be glad to have you back "
        "whenever the time is right.\n\nWith thanks,\n{signer}"
    ),
    "steward": (
        "Dear {salutation},\n\nThank you for being part of {org}. {impact_example}.\n\nBest,\n{signer}"
    ),
}

DRAFT_HEADER = "[DRAFT - for staff review. Edit, approve or discard before any use. Do not send automatically.]"


def _choose_action(segment: str, risk: float, high_risk: float) -> str:
    if segment == "New donor":
        return "second_gift"
    if segment in ("Champion", "High-value, slipping") and risk >= high_risk:
        return "personal"
    if segment in ("Hibernating",):
        return "reactivate"
    if risk >= high_risk:
        return "impact"
    return "steward"


def priority_list(
    features: pd.DataFrame,
    lapse_scores: pd.DataFrame,
    segments: pd.DataFrame,
    windows: Optional[pd.DataFrame] = None,
    high_risk_quantile: float = 0.6,
    top_n: Optional[int] = None,
    as_of=None,
    urgent_days: int = 30,
) -> pd.DataFrame:
    """Rank donors for outreach by lapse risk weighted by recent giving.

    ``priority_score = lapse_risk * log1p(amount over the last 24 months)``.
    If ``as_of`` is given, donors flagged for prompt action get a contact-by date
    within ``urgent_days`` instead of waiting for their usual giving month.
    The weighting favors donors who are both at risk and engaged recently. It
    is a starting point for staff judgment, not a decision rule.
    """
    df = features.join(lapse_scores, how="inner").join(segments[["segment"]], how="left")
    if windows is not None:
        df = df.join(windows[["usual_month", "contact_by", "timing_signal"]], how="left")
    recent_value = df["amount_last_12m"] + df["amount_prev_12m"]
    df["priority_score"] = (df["lapse_risk"] * np.log1p(recent_value)).round(4)
    high_risk = float(df["lapse_risk"].quantile(high_risk_quantile)) if len(df) else 1.0
    df["action_key"] = [
        _choose_action(s, r, high_risk) for s, r in zip(df["segment"].fillna(""), df["lapse_risk"])
    ]
    df["suggested_action"] = df["action_key"].map(ACTIONS)
    if windows is not None and as_of is not None:
        # Donors flagged for prompt action should not wait months for their usual giving month.
        soon = (pd.Timestamp(as_of) + pd.Timedelta(days=urgent_days)).date()
        urgent = df["action_key"].isin(["personal", "impact", "second_gift"]) & (df["contact_by"] > soon)
        df.loc[urgent, "contact_by"] = soon
        df.loc[urgent, "timing_signal"] = "soon (high risk)"
    cols = [
        "segment", "lapse_risk", "priority_score", "suggested_action", "action_key",
        "last_gift_date", "recency_days", "frequency", "amount_last_12m", "amount_prev_12m",
    ]
    if windows is not None:
        cols += ["usual_month", "contact_by", "timing_signal"]
    out = df[cols].sort_values("priority_score", ascending=False)
    return out.head(top_n) if top_n else out


def draft_messages(
    priorities: pd.DataFrame,
    org_name: str = "our organization",
    signer: str = "[Name, Title]",
    impact_example: str = "[add one specific, true example of recent impact]",
    link: str = "[giving link]",
    templates: Optional[Mapping[str, str]] = None,
    limit: int = 25,
) -> str:
    """Return Markdown with one editable draft per donor in the priority list.

    Drafts use the pseudonymous donor ID only. Staff add the real salutation
    inside their own CRM, so names never need to leave the organization.
    """
    tpl = dict(DEFAULT_TEMPLATES)
    if templates:
        tpl.update(templates)
    parts = [
        "# Outreach drafts",
        "",
        DRAFT_HEADER,
        "",
        "Replace every bracketed item. Check each draft against what you know about the donor; "
        "discard any that do not fit.",
        "",
    ]
    for donor_id, row in priorities.head(limit).iterrows():
        body = tpl[row["action_key"]].format(
            salutation="[donor's preferred name]", org=org_name, impact_example=impact_example,
            signer=signer, link=link,
        )
        meta = f"Segment: {row['segment']} | Lapse risk: {row['lapse_risk']:.2f} | Suggested: {row['suggested_action']}"
        if "contact_by" in row and pd.notna(row.get("contact_by")):
            meta += f" | Contact by: {row['contact_by']}"
        parts += [f"## Donor {donor_id}", "", meta, "", body, "", "---", ""]
    return "\n".join(parts)
