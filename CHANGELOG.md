# Changelog

## [0.1.0] - 2026-12-18

First public research preview.

### Added
- Gift loading and validation with column mapping and personal-information warnings.
- Pseudonymization of donor IDs with an organization-held salt.
- Synthetic gift generator for testing and demonstration.
- Per-donor features, RFM scores and plain-language segments.
- Lapse-risk scoring (logistic regression, gradient boosting, transparent rules) with temporal backtest, AUC, Brier score and calibration.
- Giving calendar and per-donor contact-by dates.
- Prioritized outreach list and staff-review message drafts.
- Markdown summary, CSV outputs and run metadata for audit.
- Command-line interface: `synth`, `pseudonymize`, `analyze`.
- Documentation: data format, methods and limitations, responsible use, evaluation protocol template, pilot-readiness checklist.

### Known limitations
- Tested on synthetic data only; not yet validated on real nonprofit data.
