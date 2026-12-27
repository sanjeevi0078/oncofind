"""How often does the "optimal" survival split fool you when a gene does nothing?

Simulates cohorts in which expression has no effect on survival, then runs
oncofind's own SurvivalAnalyzer on each one. Reports how often the best of the
17 tested splits looks significant (p < 0.05) before and after the correction.

    python scripts/cutpoint_false_positives.py --cohorts 1000 --patients 100
"""
import argparse

import numpy as np
import pandas as pd
from lifelines.statistics import logrank_test

from oncofind.core.analysis.survival import SurvivalAnalyzer


def null_cohort(rng: np.random.Generator, n: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Survival times and expression drawn independently: any 'hit' is a false positive."""
    event = rng.exponential(1500, n)
    censor = rng.exponential(2200, n)
    ids = [f"S{i}" for i in range(n)]
    clinical = pd.DataFrame({
        "sample_barcode": ids,
        "survival_days": np.minimum(event, censor),
        "censored": (censor < event).astype(int),
    })
    expression = pd.DataFrame({"GENE": rng.normal(8, 2, n)}, index=pd.Index(ids, name="sample_barcode"))
    return expression, clinical


def raw_p(expression: pd.DataFrame, clinical: pd.DataFrame, threshold: float) -> float:
    """Uncorrected log-rank p-value for one split."""
    df = clinical.merge(expression, on="sample_barcode")
    hi, lo = df[df["GENE"] >= threshold], df[df["GENE"] < threshold]
    return float(logrank_test(
        hi["survival_days"], lo["survival_days"],
        event_observed_A=1 - hi["censored"], event_observed_B=1 - lo["censored"],
    ).p_value)


def run(cohorts: int, patients: int, seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    analyzer = SurvivalAnalyzer()
    before = after = 0
    for _ in range(cohorts):
        expression, clinical = null_cohort(rng, patients)
        res = analyzer.analyze(expression, clinical, "GENE", "optimal", p_value_only=True)
        before += raw_p(expression, clinical, res.threshold_value) < 0.05
        after += res.p_value < 0.05
    return {"cohorts": cohorts, "patients": patients, "seed": seed,
            "uncorrected": int(before), "corrected": int(after)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cohorts", type=int, default=1000)
    ap.add_argument("--patients", type=int, default=100)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    r = run(a.cohorts, a.patients, a.seed)
    print(f"{r['cohorts']} cohorts of {r['patients']} patients, gene has no effect (seed {r['seed']})")
    print(f"best of 17 splits, uncorrected p < 0.05: {r['uncorrected']} ({r['uncorrected'] / r['cohorts']:.1%})")
    print(f"after Bonferroni correction:             {r['corrected']} ({r['corrected'] / r['cohorts']:.1%})")
