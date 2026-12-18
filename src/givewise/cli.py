"""Command-line interface.

Examples
--------
    givewise synth --donors 2000 --out sample_gifts.csv
    givewise analyze --gifts sample_gifts.csv --out results/
    givewise pseudonymize --gifts export.csv --out gifts_pseudonymized.csv
"""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .io import load_gifts
from .pipeline import run_analysis, write_outputs
from .privacy import pseudonymize_ids
from .synthetic import generate_gifts


def _cmd_synth(args) -> int:
    df = generate_gifts(n_donors=args.donors, start=args.start, end=args.end, seed=args.seed)
    df.to_csv(args.out, index=False)
    print(f"Wrote {len(df):,} synthetic gifts from {df['donor_id'].nunique():,} donors to {args.out}")
    return 0


def _cmd_pseudonymize(args) -> int:
    gifts = load_gifts(args.gifts)
    out, salt = pseudonymize_ids(gifts, salt=args.salt)
    out.to_csv(args.out, index=False)
    print(f"Wrote pseudonymized gifts to {args.out}")
    if args.salt is None:
        print("Salt (keep this inside your organization; do not share it with the data):")
        print(salt)
    return 0


def _cmd_analyze(args) -> int:
    gifts = load_gifts(args.gifts)
    result = run_analysis(
        gifts,
        as_of=args.as_of,
        model=args.model,
        horizon_days=args.horizon_days,
        lookback_days=args.lookback_days,
        org_name=args.org_name,
    )
    out = write_outputs(result, args.out)
    lapse = result["lapse"]
    print(f"Analysis as of {result['as_of']} written to {out}/")
    print(f"Model used: {lapse.model_name}")
    if lapse.metrics:
        print(f"Backtest AUC: {lapse.metrics['auc']} on {lapse.metrics['test_donors']:,} donors")
    for note in lapse.notes:
        print(f"Note: {note}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="givewise", description="GiveWise Open donor-retention analytics.")
    p.add_argument("--version", action="version", version=f"givewise-open {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("synth", help="Generate a synthetic gift table for testing.")
    s.add_argument("--donors", type=int, default=2000)
    s.add_argument("--start", default="2019-01-01")
    s.add_argument("--end", default="2025-12-31")
    s.add_argument("--seed", type=int, default=7)
    s.add_argument("--out", default="sample_gifts.csv")
    s.set_defaults(func=_cmd_synth)

    ps = sub.add_parser("pseudonymize", help="Replace donor IDs with salted pseudonyms.")
    ps.add_argument("--gifts", required=True)
    ps.add_argument("--out", required=True)
    ps.add_argument("--salt", default=None, help="Reuse a salt to get the same pseudonyms as before.")
    ps.set_defaults(func=_cmd_pseudonymize)

    a = sub.add_parser("analyze", help="Run the full analysis on a gift CSV.")
    a.add_argument("--gifts", required=True, help="CSV with donor_id, gift_date, amount.")
    a.add_argument("--out", default="givewise_results")
    a.add_argument("--as-of", default=None, help="Analysis date (YYYY-MM-DD); default: latest gift date.")
    a.add_argument("--model", choices=["logistic", "gbm", "rules"], default="logistic")
    a.add_argument("--horizon-days", type=int, default=365)
    a.add_argument("--lookback-days", type=int, default=730)
    a.add_argument("--org-name", default="our organization")
    a.set_defaults(func=_cmd_analyze)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
