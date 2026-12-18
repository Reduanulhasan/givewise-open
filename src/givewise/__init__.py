"""GiveWise Open: open, privacy-preserving donor-retention analytics for nonprofits.

Version 0.1 is a research preview. It has been tested on synthetic data only and
has not yet been validated on real nonprofit data. See README.md and docs/.
"""

__version__ = "0.1.0"

from .io import load_gifts
from .privacy import pseudonymize_ids, keep_minimum_columns
from .synthetic import generate_gifts
from .features import donor_features
from .segments import rfm_segments
from .lapse import backtest_and_score, LapseResult
from .timing import giving_calendar, outreach_windows
from .outreach import priority_list, draft_messages
from .pipeline import run_analysis

__all__ = [
    "__version__",
    "load_gifts",
    "pseudonymize_ids",
    "keep_minimum_columns",
    "generate_gifts",
    "donor_features",
    "rfm_segments",
    "backtest_and_score",
    "LapseResult",
    "giving_calendar",
    "outreach_windows",
    "priority_list",
    "draft_messages",
    "run_analysis",
]
