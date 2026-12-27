"""The 'optimal' split tries 17 cut-points, so its p-value must be corrected."""
import numpy as np
import pandas as pd
import pytest
from lifelines.statistics import logrank_test

from oncofind.core.analysis.survival import SurvivalAnalyzer


def cohort(seed: int, n: int = 100):
    """Expression and survival drawn independently: the gene has no effect."""
    rng = np.random.default_rng(seed)
    event, censor = rng.exponential(1500, n), rng.exponential(2200, n)
    ids = [f"S{i}" for i in range(n)]
    clinical = pd.DataFrame({
        "sample_barcode": ids,
        "survival_days": np.minimum(event, censor),
        "censored": (censor < event).astype(int),
    })
    expression = pd.DataFrame(
        {"GENE": rng.normal(8, 2, n)}, index=pd.Index(ids, name="sample_barcode")
    )
    return expression, clinical


def uncorrected_p(expression, clinical, threshold):
    df = clinical.merge(expression, on="sample_barcode")
    hi, lo = df[df["GENE"] >= threshold], df[df["GENE"] < threshold]
    return logrank_test(
        hi["survival_days"], lo["survival_days"],
        event_observed_A=1 - hi["censored"], event_observed_B=1 - lo["censored"],
    ).p_value


def test_seventeen_cutpoints_are_tested():
    assert len(SurvivalAnalyzer.PERCENTILES_TO_TEST) == 17


@pytest.mark.parametrize("seed", range(5))
def test_optimal_split_is_bonferroni_corrected(seed):
    expression, clinical = cohort(seed)
    res = SurvivalAnalyzer().analyze(expression, clinical, "GENE", "optimal", p_value_only=True)
    raw = uncorrected_p(expression, clinical, res.threshold_value)
    assert res.p_value == pytest.approx(min(1.0, raw * 17))


def test_median_split_is_not_corrected():
    expression, clinical = cohort(0)
    res = SurvivalAnalyzer().analyze(expression, clinical, "GENE", "median", p_value_only=True)
    assert res.p_value == pytest.approx(uncorrected_p(expression, clinical, res.threshold_value))


@pytest.mark.parametrize("seed", range(5))
def test_optimal_split_never_isolates_a_handful_of_patients(seed):
    expression, clinical = cohort(seed, n=30)
    res = SurvivalAnalyzer().analyze(expression, clinical, "GENE", "optimal", p_value_only=True)
    assert min(res.n_high, res.n_low) >= 5
