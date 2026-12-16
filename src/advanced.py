"""Advanced analysis: shift-share decomposition, pay regression, and index sensitivity.

1. Shift-share (2019-2024). Splits each county's private job change into
     state effect       - what the county would have gained growing at the statewide rate
     industry-mix effect - extra gain or loss from holding fast- or slow-growing sectors
     competitive effect  - what is left: the county's sectors beat or lagged the same sectors statewide
   The three parts add up exactly to the actual change.

2. Regression. OLS of county average pay on industry mix and size, with HC3 robust standard
   errors. The residual is a county's "pay premium": how much more (or less) it pays than its
   industry mix predicts.

3. Sensitivity. The Economic Vitality Index uses equal pillar weights. 10,000 random weightings
   (Dirichlet, alpha=1) test how much each county's rank depends on that choice.
"""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from analysis import choropleth, TEXT, MUTED, GRID, BLUE, ORANGE, GRAY, DIV
from matplotlib.colors import TwoSlopeNorm

ROOT = Path(__file__).resolve().parents[1]
PROC, OUT = ROOT / "data/processed", ROOT / "output"


def shift_share(sec):
    s = sec.dropna(subset=["emp_2019", "emp_2024"]).copy()
    g_state = s["emp_2024"].sum() / s["emp_2019"].sum() - 1
    by_sector = s.groupby("naics_sector")[["emp_2019", "emp_2024"]].sum()
    g_sector = (by_sector["emp_2024"] / by_sector["emp_2019"] - 1).rename("g_sector")
    s = s.join(g_sector, on="naics_sector")
    s["g_local"] = s["emp_2024"] / s["emp_2019"] - 1
    s["state_effect"] = s["emp_2019"] * g_state
    s["mix_effect"] = s["emp_2019"] * (s["g_sector"] - g_state)
    s["competitive_effect"] = s["emp_2019"] * (s["g_local"] - s["g_sector"])
    s["actual_change"] = s["emp_2024"] - s["emp_2019"]
    out = s.groupby(["area_fips", "county"])[["emp_2019", "state_effect", "mix_effect",
                                               "competitive_effect", "actual_change"]].sum().reset_index()
    for c in ["mix_effect", "competitive_effect", "actual_change"]:
        out[c + "_pct"] = 100 * out[c] / out["emp_2019"]
    return out, g_state


def pay_regression(m):
    d = m.copy()
    d["log_emp"] = np.log(d["employment_2024"])
    d["pay_k"] = d["avg_annual_pay_2024"] / 1000
    for c in ["knowledge_share", "healthcare_share", "manufacturing_share", "hospitality_share", "energy_share"]:
        d[c.replace("_share", "_pp")] = 100 * d[c]  # coefficients read as $k per percentage point
    model = smf.ols("pay_k ~ knowledge_pp + healthcare_pp + manufacturing_pp + hospitality_pp + energy_pp + log_emp",
                    data=d[d["data_quality"] == "Good"]).fit(cov_type="HC3")  # fit where industry shares are reliable
    d["predicted_pay"] = model.predict(d) * 1000
    d["pay_premium"] = d["avg_annual_pay_2024"] - d["predicted_pay"]
    d["pay_premium_pct"] = 100 * d["pay_premium"] / d["predicted_pay"]
    d.loc[d["data_quality"] != "Good", ["pay_premium", "pay_premium_pct"]] = np.nan
    return model, d


def sensitivity(m, n=10_000, seed=7):
    pillars = ["idx_pay", "idx_unemployment", "idx_job_growth", "idx_benefits"]
    X = m[pillars].to_numpy()
    W = np.random.default_rng(seed).dirichlet(np.ones(len(pillars)), size=n)
    scores = X @ W.T                                   # counties x draws
    ranks = (-scores).argsort(axis=0).argsort(axis=0) + 1
    res = pd.DataFrame({
        "county": m["county"], "base_rank": m["vitality_rank"],
        "median_rank": np.median(ranks, axis=1),
        "rank_p05": np.percentile(ranks, 5, axis=1), "rank_p95": np.percentile(ranks, 95, axis=1),
        "prob_top10": (ranks <= 10).mean(axis=1), "prob_bottom10": (ranks > len(m) - 10).mean(axis=1),
    })
    return res.sort_values("median_rank")


def main():
    m = pd.read_csv(PROC / "county_metrics.csv", dtype={"area_fips": str})
    sec = pd.read_csv(PROC / "county_sectors.csv", dtype={"area_fips": str})

    # ---------- 1. shift-share ----------
    ss, g_state = shift_share(sec)
    ss.to_csv(PROC / "county_shift_share.csv", index=False)
    assert np.allclose(ss[["state_effect", "mix_effect", "competitive_effect"]].sum(axis=1), ss["actual_change"])
    choropleth(ss.merge(m[["area_fips"]]), "competitive_effect_pct",
               "Competitive effect: job growth not explained by statewide trends (% of 2019 jobs)",
               "Shift-share, private sector 2019-2024. Blue = local industries outgrew the same industries statewide",
               "8_competitive_effect_map.png", cmap=DIV, norm=TwoSlopeNorm(0, -15, 15), fmt="{:+.1f}%")

    qual = ss.merge(m[["area_fips", "data_quality"]], on="area_fips")
    elig = qual[(qual["emp_2019"] > 5000) & (qual["data_quality"] == "Good")]
    small = qual[~qual["area_fips"].isin(elig["area_fips"])].nsmallest(1, "competitive_effect_pct").iloc[0]
    top = pd.concat([elig.nlargest(6, "competitive_effect_pct"), elig.nsmallest(6, "competitive_effect_pct")]) \
        .sort_values("competitive_effect_pct")
    fig, ax = plt.subplots(figsize=(10, 6))
    y = np.arange(len(top))
    ax.barh(y + 0.2, top["mix_effect_pct"], height=0.38, color=GRAY, label="Industry-mix effect")
    ax.barh(y - 0.2, top["competitive_effect_pct"], height=0.38, color=BLUE, label="Competitive effect")
    ax.set_yticks(y, top["county"])
    ax.axvline(0, color=MUTED, lw=0.8)
    ax.set_xlabel("% of 2019 private jobs")
    ax.legend(frameon=False, loc="lower right")
    ax.grid(axis="x", color=GRID)
    ax.set_axisbelow(True)
    ax.axhline(5.5, color=GRID, lw=1)
    ax.set_title("Local competitiveness, not industry mix, separates the winners from the laggards\n\n", loc="left")
    ax.text(0, 1.02, f"Top 6 and bottom 6 of {len(elig)} counties with 5,000+ private jobs in 2019 and good BLS coverage. "
            f"Smaller and limited-data counties are left out,\nincluding {small['county']} ({small['competitive_effect_pct']:+.1f}%), the steepest decline",
            transform=ax.transAxes, fontsize=8.5, color=MUTED)
    fig.savefig(OUT / "9_shift_share.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)

    # ---------- 2. regression ----------
    model, d = pay_regression(m)
    (OUT / "pay_regression.txt").write_text(model.summary().as_text())
    d[["area_fips", "county", "avg_annual_pay_2024", "predicted_pay", "pay_premium", "pay_premium_pct"]] \
        .to_csv(PROC / "county_pay_premium.csv", index=False)
    choropleth(d, "pay_premium_pct", "Pay premium: actual pay vs what the county's industry mix predicts",
               f"OLS on industry shares and county size (R² = {model.rsquared:.2f}). Blue = pays more than its mix predicts",
               "10_pay_premium_map.png", cmap=DIV, norm=TwoSlopeNorm(0, -20, 20), fmt="{:+.0f}%",
               note=f"Gray = limited BLS data, left out of the model. Color scale stops at ±20%; "
                    f"{d.loc[d['pay_premium_pct'].idxmax(), 'county']} is {d['pay_premium_pct'].max():+.0f}%")

    coefs = model.params.drop(["Intercept", "log_emp"])
    ci = model.conf_int().loc[coefs.index]
    labels = {"knowledge_pp": "Knowledge & finance", "healthcare_pp": "Health care", "manufacturing_pp": "Manufacturing",
              "hospitality_pp": "Tourism & hospitality", "energy_pp": "Energy & utilities"}
    order = coefs.sort_values().index
    fig, ax = plt.subplots(figsize=(9, 4))
    for i, k in enumerate(order):
        col = BLUE if ci.loc[k, 0] > 0 else (ORANGE if ci.loc[k, 1] < 0 else GRAY)
        ax.plot([ci.loc[k, 0] * 1000, ci.loc[k, 1] * 1000], [i, i], color=col, lw=2)
        ax.scatter(coefs[k] * 1000, i, color=col, s=60, zorder=3, edgecolor="white", linewidth=1.5)
        ax.text(ci.loc[k, 1] * 1000 + 40, i, ("+" if coefs[k] >= 0 else "-") + f"${abs(coefs[k]) * 1000:,.0f}", va="center", fontsize=8.5, color=TEXT)
    ax.set_yticks(range(len(order)), [labels[k] for k in order])
    ax.axvline(0, color=MUTED, lw=0.8)
    ax.set_xlabel("Change in county average pay per +1 percentage point of jobs in the sector ($, 95% CI)")
    ax.grid(axis="x", color=GRID)
    ax.set_title("Knowledge-sector jobs add the most to a county's average pay\n", loc="left")
    ax.text(0, 1.02, "Relative to the rest of the job mix (mostly retail, admin, construction and other services). "
            "Gray = not significant", transform=ax.transAxes, fontsize=8.5, color=MUTED)
    fig.savefig(OUT / "11_pay_regression.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)

    # ---------- 3. sensitivity ----------
    sens = sensitivity(m)
    sens.to_csv(PROC / "vitality_rank_sensitivity.csv", index=False)
    show = sens.nsmallest(15, "base_rank").sort_values("base_rank").iloc[::-1]  # rows follow the dot
    fig, ax = plt.subplots(figsize=(9, 5.4))
    for i, r in enumerate(show.itertuples()):
        ax.plot([r.rank_p05, r.rank_p95], [i, i], color=BLUE, lw=6, alpha=0.35, solid_capstyle="round")
        ax.scatter(r.base_rank, i, color=BLUE, s=40, zorder=3, edgecolor="white", linewidth=1.5)
        ax.text(r.rank_p95 + 0.6, i, f"top-10 in {r.prob_top10:.0%} of weightings", va="center", fontsize=8, color=MUTED)
    ax.set_yticks(range(len(show)), show["county"])
    ax.set_xlabel("Rank (dot = equal weights; bar = 90% of 10,000 random weightings)")
    ax.set_xlim(0, max(show["rank_p95"]) + 14)
    ax.grid(axis="x", color=GRID)
    ax.set_title("The top of the index is robust to how the pillars are weighted\n", loc="left")
    ax.text(0, 1.02, "Top 15 counties under equal weights, in that order", transform=ax.transAxes, fontsize=8.5, color=MUTED)
    fig.savefig(OUT / "12_rank_sensitivity.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)

    summary = {
        "shift_share_state_growth": g_state,
        "shift_share_top_competitive": ss.nlargest(5, "competitive_effect_pct")[["county", "competitive_effect_pct"]].round(1).values.tolist(),
        "shift_share_bottom_competitive": ss.nsmallest(5, "competitive_effect_pct")[["county", "competitive_effect_pct"]].round(1).values.tolist(),
        "share_counties_comp_explains_more": float((ss["competitive_effect"].abs() > ss["mix_effect"].abs()).mean()),
        "regression_r2": model.rsquared, "regression_adj_r2": model.rsquared_adj, "regression_n": int(model.nobs),
        "coefs_per_pp": {labels[k]: [round(coefs[k] * 1000), round(model.pvalues[k], 4)] for k in coefs.index},
        "top_pay_premium": d.dropna(subset=["pay_premium_pct"]).nlargest(5, "pay_premium_pct")[["county", "pay_premium_pct"]].round(1).values.tolist(),
        "bottom_pay_premium": d.dropna(subset=["pay_premium_pct"]).nsmallest(5, "pay_premium_pct")[["county", "pay_premium_pct"]].round(1).values.tolist(),
        "sensitivity_top5": sens.head(5)[["county", "median_rank", "rank_p05", "rank_p95", "prob_top10"]].round(2).values.tolist(),
        "always_top10": sens.loc[sens["prob_top10"] > 0.9, "county"].tolist(),
    }
    (OUT / "advanced_findings.json").write_text(json.dumps(summary, indent=2, default=float))
    print(json.dumps(summary, indent=2, default=float))
    print(model.summary())


if __name__ == "__main__":
    main()
