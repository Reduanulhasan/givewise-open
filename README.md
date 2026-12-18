# GiveWise Open

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25369455.svg)](https://doi.org/10.5281/zenodo.25369455)

**Open, privacy-preserving donor-retention analytics for small and mid-sized nonprofits.**

GiveWise Open helps nonprofit staff see which donors may be about to stop giving, decide whom to reach first, and prepare thoughtful outreach, using only a simple export of past gifts. It is free, runs on a laptop, and never contacts donors itself.

> **Status: v0.1, research preview.** This release has been tested on **synthetic data only**. It has not yet been validated on real nonprofit data, and its scores are decision support for trained staff, not decisions. Field evaluation with partner nonprofits is planned under written data-protection agreements (see [docs/evaluation-protocol-template.md](docs/evaluation-protocol-template.md)).

## Why this exists

Small nonprofits depend on everyday donors but rarely have analysts to notice when a loyal supporter quietly stops giving. Larger organizations use donor analytics routinely; most neighborhood organizations cannot afford it. GiveWise Open aims to make transparent, well-documented retention methods available to any organization at no cost, together with templates for using them responsibly.

## What it does

| Step | Output | Method |
| --- | --- | --- |
| Donor profiles | `features.csv` | Recency, frequency, amounts, last-12-month vs prior-12-month giving, tenure, typical giving month |
| Segments | `segments.csv` | Recency-frequency-monetary (RFM) scores 1–5 and plain-language segments such as *Champion*, *At risk*, *New donor* |
| Lapse risk | `lapse_scores.csv` | Probability that a recent donor makes no gift in the next 12 months: logistic regression (default), gradient boosting, or a transparent rules score for small datasets |
| Backtest | `summary.md`, `backtest_calibration.csv` | Model trained on an earlier period and tested on a later one: AUC, Brier score, calibration by decile |
| Timing | `giving_calendar.csv` | When gifts arrive by month, and a suggested contact-by date for each donor |
| Priorities | `priority_list.csv` | Donors ranked by lapse risk weighted by recent giving, with a suggested type of outreach |
| Drafts | `drafts.md` | Editable message drafts, clearly marked for staff review, with no donor names |
| Audit trail | `run_metadata.json` | Version, parameters, metrics and a fingerprint of the input data |

## Quick start

Requires Python 3.9 or newer.

```bash
git clone https://github.com/Reduanulhasan/givewise-open.git
cd givewise-open
pip install -e .

# Try it on synthetic data
givewise synth --donors 2000 --out sample_gifts.csv
givewise analyze --gifts sample_gifts.csv --out results/ --org-name "Example Community Center"
```

Then open `results/summary.md`.

To use your own data, export one row per gift with three columns (see [docs/data-format.md](docs/data-format.md)):

```csv
donor_id,gift_date,amount
10442,2024-03-15,50.00
10442,2024-11-29,75.00
20981,2025-06-02,25.00
```

If your columns have other names, map them in Python:

```python
from givewise import load_gifts, run_analysis
from givewise.pipeline import write_outputs

gifts = load_gifts("export.csv", column_map={"Constituent ID": "donor_id", "Gift Date": "gift_date", "Gift Amount": "amount"})
result = run_analysis(gifts, org_name="Example Community Center")
write_outputs(result, "results/")
```

## Privacy by design

- GiveWise needs **no names, emails, phone numbers or addresses**. It warns if such columns are present and ignores them.
- `givewise pseudonymize` replaces donor IDs with salted hashes. The organization keeps the salt and can map results back inside its own CRM.
- Message drafts contain placeholders, not donor names; staff personalize them inside their own systems.
- Nothing is sent anywhere. All processing is local.

Read [docs/responsible-use.md](docs/responsible-use.md) before using real data.

## How to read the results

- **AUC** measures how well the score ranked donors who lapsed above those who did not in a past period (0.5 = chance, 1.0 = perfect).
- **Calibration** compares predicted and observed lapse rates by risk decile. Large gaps mean probabilities should be read as rankings only.
- With fewer than about 200 recent donors, or too few lapses or renewals, GiveWise uses the transparent **rules** score and says so.

Results on synthetic data say nothing about real-world performance. See [docs/methods.md](docs/methods.md) for definitions and known limitations.

## Project structure

```
src/givewise/     package: io, privacy, synthetic, features, segments, lapse, timing, outreach, report, pipeline, cli
docs/             data format, methods, responsible use, evaluation protocol template, pilot-readiness checklist
examples/         quickstart script
tests/            automated tests (pytest)
```

## Roadmap

- **v0.1** (this release): core analytics, backtesting, privacy helpers, governance templates, synthetic data.
- **v0.2**: lessons from the first supervised pilot; import presets for common nonprofit CRM exports.
- **v0.3**: multi-site evaluation results; plain-language implementation guide; recorded staff trainings.

Planned features are goals, not commitments, and depend on pilot findings.

## Citing

If you use GiveWise Open in research or practice, please cite it as Hasan, R. (2026). *GiveWise Open* (v0.1.0). Zenodo. https://doi.org/10.5281/zenodo.25369455, or use [CITATION.cff](CITATION.cff) (GitHub shows a "Cite this repository" button).

## Contributing and feedback

Nonprofit practitioners, researchers and developers are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md). Please never post real donor data in issues.

## Author

Reduanul Hasan · [ORCID 0009-0009-2002-9904](https://orcid.org/0009-0009-2002-9904)

Development note: parts of this codebase were written with the help of AI coding assistance and reviewed by the author.

## License

MIT. See [LICENSE](LICENSE).
