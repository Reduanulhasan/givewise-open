# Contributing

Thank you for helping make donor analytics accessible to small nonprofits.

## Ways to help

- **Practitioners:** tell us which CRM exports you use, what results were confusing, and what would make the outputs more useful. Open an issue.
- **Researchers:** review the methods in `docs/methods.md`, suggest evaluation designs, or share comparable findings.
- **Developers:** fix bugs, add import presets for common CRM exports, improve tests and documentation.

## Ground rules

- **Never share real donor data** in issues, pull requests, tests or examples. Use `givewise synth` to reproduce problems.
- Keep methods transparent: new models need a plain-language explanation and backtest results on synthetic data.
- Follow `docs/responsible-use.md`.

## Development setup

```bash
pip install -e ".[dev]"
pytest
```

Please add or update tests for any change in behavior, and describe the change in `CHANGELOG.md`.

## Conduct

Be respectful and constructive. Harassment of any kind is not tolerated.
