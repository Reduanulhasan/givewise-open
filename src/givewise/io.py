"""Loading and validating gift data.

GiveWise works from one table of gifts: one row per gift, with at least a donor
identifier, a gift date and an amount. Most nonprofit CRMs can export this as CSV.
"""

from __future__ import annotations

import warnings
from pathlib import Path
from typing import Mapping, Optional, Union

import pandas as pd

REQUIRED_COLUMNS = ("donor_id", "gift_date", "amount")
OPTIONAL_COLUMNS = ("channel", "campaign")

# Column names that usually hold personal information. GiveWise does not need
# any of them, and warns if they are present.
PII_HINTS = (
    "name", "first", "last", "email", "e-mail", "phone", "mobile", "address",
    "street", "city", "zip", "postal", "ssn", "birth", "dob",
)


def detect_pii_columns(df: pd.DataFrame) -> list:
    """Return column names that look like personal information."""
    found = []
    for col in df.columns:
        low = str(col).lower()
        if col in REQUIRED_COLUMNS or col in OPTIONAL_COLUMNS:
            continue
        if any(hint in low for hint in PII_HINTS):
            found.append(col)
    return found


def load_gifts(
    source: Union[str, Path, pd.DataFrame],
    column_map: Optional[Mapping[str, str]] = None,
    date_format: Optional[str] = None,
) -> pd.DataFrame:
    """Load a gift table from a CSV path or DataFrame and validate it.

    Parameters
    ----------
    source:
        Path to a CSV file, or a DataFrame.
    column_map:
        Optional mapping from your export's column names to GiveWise names, for
        example ``{"Constituent ID": "donor_id", "Gift Date": "gift_date",
        "Gift Amount": "amount"}``.
    date_format:
        Optional ``strftime`` format for the date column, if automatic parsing
        fails.

    Returns
    -------
    DataFrame with columns ``donor_id`` (str), ``gift_date`` (datetime64),
    ``amount`` (float) and any optional columns present, sorted by date.
    Rows with missing values or non-positive amounts (refunds, reversals) are
    dropped with a warning.
    """
    if isinstance(source, pd.DataFrame):
        df = source.copy()
    else:
        df = pd.read_csv(source)

    if column_map:
        df = df.rename(columns=dict(column_map))

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(
            f"Missing required column(s): {missing}. Found: {list(df.columns)}. "
            "Use column_map to rename your export's columns."
        )

    pii = detect_pii_columns(df)
    if pii:
        warnings.warn(
            f"Columns that may hold personal information were found and will be "
            f"ignored: {pii}. GiveWise needs only donor_id, gift_date and amount. "
            "Consider removing them before sharing data.",
            stacklevel=2,
        )

    keep = list(REQUIRED_COLUMNS) + [c for c in OPTIONAL_COLUMNS if c in df.columns]
    df = df[keep].copy()

    df["donor_id"] = df["donor_id"].astype(str).str.strip()
    df["gift_date"] = pd.to_datetime(df["gift_date"], format=date_format, errors="coerce")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")

    n_before = len(df)
    df = df.dropna(subset=list(REQUIRED_COLUMNS))
    df = df[(df["donor_id"] != "") & (df["donor_id"].str.lower() != "nan")]
    n_invalid = n_before - len(df)

    n_nonpositive = int((df["amount"] <= 0).sum())
    df = df[df["amount"] > 0]

    if n_invalid:
        warnings.warn(f"Dropped {n_invalid} row(s) with missing or unreadable values.", stacklevel=2)
    if n_nonpositive:
        warnings.warn(
            f"Dropped {n_nonpositive} row(s) with zero or negative amounts (refunds or reversals).",
            stacklevel=2,
        )
    if df.empty:
        raise ValueError("No valid gifts remain after validation.")

    df["amount"] = df["amount"].astype(float)
    return df.sort_values(["gift_date", "donor_id"]).reset_index(drop=True)
