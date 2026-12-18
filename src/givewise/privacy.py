"""Data-minimization helpers.

These helpers support, but do not replace, an organization's own data policy and
a written agreement covering access, retention and deletion. See
docs/responsible-use.md.
"""

from __future__ import annotations

import hashlib
import secrets
from typing import Iterable, Optional, Tuple

import pandas as pd

from .io import OPTIONAL_COLUMNS, REQUIRED_COLUMNS


def pseudonymize_ids(
    df: pd.DataFrame,
    column: str = "donor_id",
    salt: Optional[str] = None,
    prefix: str = "G",
) -> Tuple[pd.DataFrame, str]:
    """Replace donor identifiers with salted SHA-256 pseudonyms.

    The same salt always gives the same pseudonym, so the organization can map
    results back to its CRM. Keep the salt inside the organization and never
    share it with the analyst together with the data.

    Returns the new DataFrame and the salt used.
    """
    if salt is None:
        salt = secrets.token_hex(16)
    out = df.copy()

    def _hash(value: object) -> str:
        digest = hashlib.sha256(f"{salt}:{value}".encode("utf-8")).hexdigest()
        return f"{prefix}{digest[:12]}"

    out[column] = out[column].astype(str).map(_hash)
    return out, salt


def keep_minimum_columns(df: pd.DataFrame, extra: Iterable[str] = ()) -> pd.DataFrame:
    """Keep only the columns GiveWise needs (plus any named in ``extra``)."""
    allowed = list(REQUIRED_COLUMNS) + list(OPTIONAL_COLUMNS) + list(extra)
    return df[[c for c in df.columns if c in allowed]].copy()
