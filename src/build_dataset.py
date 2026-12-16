"""Build the county-level analytical dataset from the raw BLS extracts.

Inputs  (data/raw/, written by fetch_bls.py)
    pa_counties.csv                          FIPS -> county name
    qcew_county_totals_2014_2024.csv         all-ownership totals, 2014-2024
    qcew_county_ownership_2024.csv           federal / state / local / private split
    qcew_county_private_sector_2019_2024.csv private employment and pay by NAICS sector
    laus_county_unemployment.csv             2024 average and latest unemployment rate
    ecec_private_industry_2026q2.csv         employer cost per hour worked, by industry
    ecec_region_2026q2.csv                   employer cost per hour worked, by region

Outputs (data/processed/ and tableau/)
    county_metrics.csv     one row per county, every KPI used in the dashboard
    county_sectors.csv     one row per county x sector (Tableau drill-down)
    county_trend.csv       one row per county x year, 2014-2024
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, PROC, TAB = ROOT / "data/raw", ROOT / "data/processed", ROOT / "tableau"

# CPI-U, U.S. city average, annual averages (BLS series CUUR0000SA0)
CPI = {2014: 236.736, 2019: 255.657, 2024: 313.689}

SECTOR_NAMES = {
    "11": "Agriculture & forestry", "21": "Mining, oil & gas", "22": "Utilities",
    "23": "Construction", "31": "Manufacturing", "42": "Wholesale trade",
    "44": "Retail trade", "48": "Transportation & warehousing", "51": "Information",
    "52": "Finance & insurance", "53": "Real estate", "54": "Professional & technical services",
    "55": "Management of companies", "56": "Administrative & waste services",
    "61": "Educational services", "62": "Health care & social assistance",
    "71": "Arts & recreation", "72": "Accommodation & food services", "81": "Other services",
}

# QCEW NAICS sector -> closest published ECEC industry series
SECTOR_TO_ECEC = {
    "11": "Goods-producing industries", "21": "Goods-producing industries",
    "22": "Utilities industry", "23": "Construction industry",
    "31": "Manufacturing industry", "42": "Wholesale trade industry",
    "44": "Retail trade industry", "48": "Transportation and warehousing industry",
    "51": "Information industry", "52": "Finance and insurance industry",
    "53": "Real estate and rental and leasing industry",
    "54": "Professional, scientific, and technical services industry",
    "55": "Professional and business services industry",
    "56": "Administrative and waste services industry",
    "61": "Educational services industry", "62": "Health care and social assistance industry",
    "71": "Leisure and hospitality industry", "72": "Accommodation and food services industry",
    "81": "Other services industry",
}
COMPONENTS = ["wages", "total_benefits", "paid_leave", "supplemental_pay",
              "insurance", "retirement", "legally_required"]


def load():
    names = pd.read_csv(RAW / "pa_counties.csv", dtype=str)
    tot = pd.read_csv(RAW / "qcew_county_totals_2014_2024.csv", dtype={"area_fips": str})
    own = pd.read_csv(RAW / "qcew_county_ownership_2024.csv", dtype={"area_fips": str, "own_code": str})
    sec = pd.read_csv(RAW / "qcew_county_private_sector_2019_2024.csv",
                      dtype={"area_fips": str, "naics_sector": str})
    laus = pd.read_csv(RAW / "laus_county_unemployment.csv", dtype={"area_fips": str})
    ecec = pd.read_csv(RAW / "ecec_private_industry_2026q2.csv").set_index("industry")
    region = pd.read_csv(RAW / "ecec_region_2026q2.csv").set_index("area")
    return names, tot, own, sec, laus, ecec, region


def benefits_model(sec, ecec, region):
    """Estimate employer compensation cost per hour for each county.

    ECEC is published nationally and by census division, not by county. The
    county estimate re-weights the national industry costs by each county's
    private-sector employment mix (QCEW), then scales each component by the
    Middle Atlantic / U.S. ratio so levels reflect the region PA sits in.
    The result isolates how much of a county's benefits picture is explained
    by WHICH industries employ its workers.
    """
    s = sec.dropna(subset=["emp_2024"]).copy()
    s["ecec_series"] = s["naics_sector"].map(SECTOR_TO_ECEC)
    rates = ecec.loc[s["ecec_series"], COMPONENTS].to_numpy()
    for i, c in enumerate(COMPONENTS):
        s[c] = rates[:, i] * s["emp_2024"]
    g = s.groupby("area_fips")
    out = g[COMPONENTS].sum().div(g["emp_2024"].sum(), axis=0)
    out.columns = [f"est_{c}_hr_natl_rates" for c in COMPONENTS]
    adj = region.loc["Middle Atlantic", COMPONENTS] / region.loc["United States", COMPONENTS]
    for c in COMPONENTS:
        out[f"est_{c}_hr"] = out[f"est_{c}_hr_natl_rates"] * adj[c]
    out["est_total_comp_hr"] = out["est_wages_hr"] + out["est_total_benefits_hr"]
    out["est_benefit_share_of_comp"] = out["est_total_benefits_hr"] / out["est_total_comp_hr"]
    out["model_coverage_emp"] = g["emp_2024"].sum()
    return out


def main():
    names, tot, own, sec, laus, ecec, region = load()
    PROC.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)

    # ---------- trend table ----------
    trend = tot.merge(names, on="area_fips", how="left")
    trend.loc[trend["area_fips"] == "42000", "county"] = "Pennsylvania (statewide)"
    trend["avg_annual_pay_real_2024usd"] = trend["avg_annual_pay"] * CPI[2024] / trend["year"].map(
        lambda y: CPI.get(y, np.nan))
    trend["emp_index_2019_100"] = trend.groupby("area_fips")["annual_avg_emplvl"].transform(
        lambda x: 100 * x / x[trend.loc[x.index, "year"] == 2019].iloc[0])
    trend.to_csv(PROC / "county_trend.csv", index=False)

    wide = tot.pivot(index="area_fips", columns="year")
    m = pd.DataFrame(index=wide.index)
    m["employment_2024"] = wide[("annual_avg_emplvl", 2024)]
    m["establishments_2024"] = wide[("annual_avg_estabs", 2024)]
    m["avg_annual_pay_2024"] = wide[("avg_annual_pay", 2024)]
    m["avg_weekly_pay_2024"] = m["avg_annual_pay_2024"] / 52
    m["job_growth_2019_2024"] = wide[("annual_avg_emplvl", 2024)] / wide[("annual_avg_emplvl", 2019)] - 1
    m["job_growth_2014_2024"] = wide[("annual_avg_emplvl", 2024)] / wide[("annual_avg_emplvl", 2014)] - 1
    m["pay_growth_nominal_2019_2024"] = wide[("avg_annual_pay", 2024)] / wide[("avg_annual_pay", 2019)] - 1
    m["pay_growth_real_2019_2024"] = (1 + m["pay_growth_nominal_2019_2024"]) * CPI[2019] / CPI[2024] - 1
    m["pandemic_job_drop_2020"] = wide[("annual_avg_emplvl", 2020)] / wide[("annual_avg_emplvl", 2019)] - 1
    state = m.loc["42000"].copy()
    m = m.drop(index="42000")

    # ---------- ownership: public-sector share and pay premium ----------
    o = own.pivot(index="area_fips", columns="own_code", values="annual_avg_emplvl").fillna(0)
    m["private_employment_2024"] = o["5"].where(o["5"] > 0)
    # BLS suppresses an ownership row (reported as 0) when it would reveal one employer,
    # e.g. Penn State in Centre County. Leave the public share blank in those counties.
    suppressed = (o[["2", "3", "5"]] == 0).any(axis=1)
    m["public_sector_share"] = (o[["1", "2", "3"]].sum(axis=1) / m["employment_2024"]).where(~suppressed)

    # ---------- unemployment ----------
    m = m.join(laus.set_index("area_fips")[["unemp_rate_2024_avg", "unemp_rate_latest", "latest_period"]])

    # ---------- industry structure ----------
    s = sec.dropna(subset=["emp_2024"]).copy()
    s["share"] = s["emp_2024"] / s.groupby("area_fips")["emp_2024"].transform("sum")
    piv = s.pivot(index="area_fips", columns="naics_sector", values="share").fillna(0)
    m["healthcare_share"] = piv.get("62", 0)
    m["manufacturing_share"] = piv.get("31", 0)
    m["hospitality_share"] = piv.get("72", 0) + piv.get("71", 0)
    m["energy_share"] = piv.get("21", 0) + piv.get("22", 0)
    m["knowledge_share"] = piv[[c for c in ["51", "52", "54", "55"] if c in piv]].sum(axis=1)
    m["industry_hhi"] = (piv ** 2).sum(axis=1)  # 1/HHI = "effective number of industries"
    m["effective_num_industries"] = 1 / m["industry_hhi"]
    top = s[s["emp_2024"] >= 100].sort_values("lq_emp_2024", ascending=False).groupby("area_fips").head(1)
    m = m.join(top.set_index("area_fips")[["naics_sector", "lq_emp_2024"]].rename(
        columns={"naics_sector": "top_specialization_naics", "lq_emp_2024": "top_specialization_lq"}))
    m["top_specialization"] = m["top_specialization_naics"].map(SECTOR_NAMES)

    # ---------- benefits model ----------
    bm = benefits_model(sec, ecec, region)
    m = m.join(bm)
    m["model_coverage_share"] = m["model_coverage_emp"] / m["private_employment_2024"]

    # ---------- Economic Vitality Index (Pennsylvania = 100) ----------
    # Modelled on NC Commerce's County Economic Vitality Index, with a benefits pillar added.
    pa_unemp = (m["unemp_rate_2024_avg"] * m["employment_2024"]).sum() / m["employment_2024"].sum()
    pa_ben = (m["est_total_benefits_hr"] * m["model_coverage_emp"]).sum() / m["model_coverage_emp"].sum()
    m["idx_pay"] = 100 * m["avg_annual_pay_2024"] / state["avg_annual_pay_2024"]
    m["idx_unemployment"] = 100 * pa_unemp / m["unemp_rate_2024_avg"]
    m["idx_job_growth"] = 100 * (1 + m["job_growth_2019_2024"]) / (1 + state["job_growth_2019_2024"])
    m["idx_benefits"] = 100 * m["est_total_benefits_hr"] / pa_ben
    pillars = ["idx_pay", "idx_unemployment", "idx_job_growth", "idx_benefits"]
    m["vitality_index"] = m[pillars].mean(axis=1)
    m["vitality_rank"] = m["vitality_index"].rank(ascending=False).astype(int)
    m["vitality_tier"] = pd.qcut(m["vitality_index"], 5,
                                 labels=["Bottom 20%", "Lower 20%", "Middle 20%", "Upper 20%", "Top 20%"])

    # ---------- economic-base archetypes ----------
    # Economic-base analysis: group sectors into export clusters and measure each cluster's
    # "surplus" share of jobs versus the statewide mix (share - state share). A raw location
    # quotient overstates tiny sectors (a few hundred gas jobs give LQ 10+), so the label
    # goes to the cluster with the largest surplus, if it is at least 3 percentage points.
    groups = {"Energy & natural resources": ["11", "21", "22"], "Manufacturing": ["31"],
              "Logistics & distribution": ["42", "48"], "Eds & meds": ["61", "62"],
              "Tourism & hospitality": ["71", "72"], "Knowledge & finance": ["51", "52", "54", "55"]}
    emp = s.pivot(index="area_fips", columns="naics_sector", values="emp_2024").fillna(0)
    g_emp = pd.DataFrame({g: emp[[c for c in cols if c in emp]].sum(axis=1) for g, cols in groups.items()})
    g_share = g_emp.div(emp.sum(axis=1), axis=0)
    g_lq = g_share / (g_emp.sum() / emp.values.sum())
    for g in groups:
        m[f"lq_{g.split()[0].lower()}"] = g_lq[g]
    surplus = g_share - g_emp.sum() / emp.values.sum()
    m["archetype"] = surplus.idxmax(axis=1).where(surplus.max(axis=1) >= 0.03, "Diversified")
    m["archetype_surplus_pp"] = 100 * surplus.max(axis=1)
    m["data_quality"] = np.where(~(m["model_coverage_share"] >= 0.75),
                                 "Limited (BLS suppressed >25% of private jobs)", "Good")

    m = names.set_index("area_fips").join(m, how="right")
    m.index.name = "area_fips"
    m = m.reset_index()
    m.to_csv(PROC / "county_metrics.csv", index=False)

    s = s.merge(names, on="area_fips")
    s["sector"] = s["naics_sector"].map(SECTOR_NAMES)
    s["emp_growth_2019_2024"] = s["emp_2024"] / s["emp_2019"] - 1
    s["ecec_benefits_hr_natl"] = s["naics_sector"].map(SECTOR_TO_ECEC).map(ecec["total_benefits"])
    s.drop(columns=["share"]).assign(share_of_private_emp=s["share"]).to_csv(PROC / "county_sectors.csv", index=False)

    # Tableau-ready copies (Tableau geocodes "County" + "State" automatically)
    for f in ["county_metrics", "county_sectors", "county_trend"]:
        df = pd.read_csv(PROC / f"{f}.csv", dtype={"area_fips": str})
        df.insert(1, "state", "Pennsylvania")
        df.to_csv(TAB / f"{f}.csv", index=False)

    print(f"counties: {len(m)}  |  statewide 2024 pay ${state['avg_annual_pay_2024']:,.0f}  |  "
          f"PA unemployment (emp-weighted) {pa_unemp:.2f}%")


if __name__ == "__main__":
    main()
