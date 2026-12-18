"""When donors give: an organization-level calendar and per-donor outreach windows."""

from __future__ import annotations

import pandas as pd

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def giving_calendar(gifts: pd.DataFrame) -> pd.DataFrame:
    """Gift counts, amounts and donors by calendar month (all years combined)."""
    g = gifts.assign(month=gifts["gift_date"].dt.month)
    tab = g.groupby("month").agg(gifts=("amount", "size"), amount=("amount", "sum"), donors=("donor_id", "nunique"))
    tab = tab.reindex(range(1, 13), fill_value=0)
    tab["share_of_gifts"] = (tab["gifts"] / max(tab["gifts"].sum(), 1)).round(3)
    tab.insert(0, "month_name", MONTHS)
    tab.index.name = "month"
    return tab.reset_index()


def outreach_windows(features: pd.DataFrame, as_of, lead_days: int = 21) -> pd.DataFrame:
    """Suggest a contact-by date ahead of each donor's usual giving month.

    The window is the first day of the donor's most common giving month, at its
    next occurrence after ``as_of``, minus ``lead_days``. For donors with a
    single gift this is a weak signal and is flagged as such.
    """
    as_of = pd.Timestamp(as_of).normalize()
    rows = []
    for donor_id, row in features.iterrows():
        month = int(row["typical_month"])
        year = as_of.year if month > as_of.month else as_of.year + 1
        window_start = pd.Timestamp(year=year, month=month, day=1)
        contact_by = max(window_start - pd.Timedelta(days=lead_days), as_of + pd.Timedelta(days=1))
        rows.append(
            {
                "donor_id": donor_id,
                "usual_month": MONTHS[month - 1],
                "contact_by": contact_by.date(),
                "timing_signal": "weak (one gift)" if row["frequency"] < 2 else "pattern",
            }
        )
    return pd.DataFrame(rows).set_index("donor_id")
