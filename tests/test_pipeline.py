"""Data-quality and method tests. Run with:  pytest -q"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from advanced import shift_share, sensitivity  # noqa: E402

RAW, PROC = ROOT / "data/raw", ROOT / "data/processed"


@pytest.fixture(scope="module")
def metrics():
    return pd.read_csv(PROC / "county_metrics.csv", dtype={"area_fips": str})


@pytest.fixture(scope="module")
def sectors():
    return pd.read_csv(PROC / "county_sectors.csv", dtype={"area_fips": str})


def test_all_67_counties_once(metrics):
    assert len(metrics) == 67
    assert metrics["area_fips"].is_unique
    assert metrics["area_fips"].str.match(r"^42\d{3}$").all()


def test_totals_one_row_per_county_year():
    t = pd.read_csv(RAW / "qcew_county_totals_2014_2024.csv", dtype={"area_fips": str})
    assert not t.duplicated(["area_fips", "year"]).any()
    assert set(t["year"]) == set(range(2014, 2025))


def test_counties_never_exceed_statewide_total():
    t = pd.read_csv(RAW / "qcew_county_totals_2014_2024.csv", dtype={"area_fips": str})
    counties = t[t["area_fips"] != "42000"].groupby("year")["annual_avg_emplvl"].sum()
    state = t[t["area_fips"] == "42000"].set_index("year")["annual_avg_emplvl"]
    ratio = counties / state
    assert ((ratio > 0.9) & (ratio <= 1.0)).all()


def test_ecec_components_add_up():
    e = pd.read_csv(RAW / "ecec_private_industry_2026q2.csv")
    parts = e[["paid_leave", "supplemental_pay", "insurance", "retirement", "legally_required"]].sum(axis=1)
    assert np.allclose(parts, e["total_benefits"], atol=0.03)
    assert np.allclose(e["wages"] + e["total_benefits"], e["total_comp"], atol=0.03)


def test_benefits_model_within_published_range(metrics):
    e = pd.read_csv(RAW / "ecec_private_industry_2026q2.csv")
    lo, hi = e["total_benefits"].min(), e["total_benefits"].max() * 17.46 / 14.07
    assert metrics["est_total_benefits_hr"].between(lo, hi).all()


def test_model_coverage_not_above_100pct(metrics):
    assert (metrics["model_coverage_share"].dropna() <= 1.001).all()


def test_index_pillars_centered_on_state(metrics):
    for c in ["idx_pay", "idx_unemployment", "idx_job_growth", "idx_benefits"]:
        assert 60 < metrics[c].median() < 120


def test_shift_share_adds_up(sectors):
    ss, _ = shift_share(sectors)
    parts = ss[["state_effect", "mix_effect", "competitive_effect"]].sum(axis=1)
    assert np.allclose(parts, ss["actual_change"])


def test_sensitivity_ranks_are_valid(metrics):
    s = sensitivity(metrics, n=500)
    assert s["median_rank"].between(1, 67).all()
    assert s["prob_top10"].between(0, 1).all()
    # with equal-ish weights the #1 county should stay near the top
    assert s.iloc[0]["rank_p95"] <= 5
