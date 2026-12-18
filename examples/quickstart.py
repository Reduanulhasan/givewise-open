"""Run GiveWise Open end to end on synthetic data.

    python examples/quickstart.py
"""

from givewise import generate_gifts, run_analysis
from givewise.pipeline import write_outputs

gifts = generate_gifts(n_donors=2000, seed=7)
result = run_analysis(gifts, as_of="2025-12-31", model="logistic", org_name="Example Community Center")
out = write_outputs(result, "example_results")

lapse = result["lapse"]
print(f"Model: {lapse.model_name}  Backtest AUC: {lapse.metrics.get('auc')}")
print(result["segments"]["segment"].value_counts().to_string())
print("\nTop 5 donors to contact:")
print(result["priorities"].head(5)[["segment", "lapse_risk", "suggested_action", "contact_by"]].to_string())
print(f"\nAll outputs written to {out}/")
