"""Charts and headline findings for the README.

Run after build_dataset.py:  python src/analysis.py
Writes PNG charts to output/ and a findings summary to output/findings.md.
"""
import json
from pathlib import Path
from urllib.request import urlopen

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import PatchCollection
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm, Normalize
from matplotlib.patches import Polygon

ROOT = Path(__file__).resolve().parents[1]
PROC, RAW, OUT = ROOT / "data/processed", ROOT / "data/raw", ROOT / "output"
GEO = RAW / "pa_counties.geojson"
GEO_URL = "https://raw.githubusercontent.com/plotly/datasets/master/geojson-counties-fips.json"

TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE, AQUA, GRAY = "#257de0", "#f47230", "#00b894", "#b8b8b8"
SEQ = LinearSegmentedColormap.from_list("seq", ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
DIV = LinearSegmentedColormap.from_list("div", ["#c43b3c", "#ec8a8a", "#efefef", "#84b9f3", "#1757ac"])

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
    "axes.titleweight": "bold", "axes.titlesize": 13, "axes.titlelocation": "left", "figure.dpi": 150,
})


def pa_geometry():
    if not GEO.exists():
        allc = json.load(urlopen(GEO_URL))
        pa = {"type": "FeatureCollection", "features": [f for f in allc["features"] if f["id"].startswith("42")]}
        GEO.write_text(json.dumps(pa))
    return json.loads(GEO.read_text())


def choropleth(m, col, title, subtitle, fname, cmap=SEQ, norm=None, fmt="{:.0f}", label_top=5, note=None):
    geo = pa_geometry()
    vals = m.set_index("area_fips")[col]
    names = m.set_index("area_fips")["county"]
    fig, ax = plt.subplots(figsize=(10, 6.2))
    patches, colors, centers = [], [], {}
    norm = norm or Normalize(vals.min(), vals.max())
    for f in geo["features"]:
        fips = f["id"]
        polys = f["geometry"]["coordinates"]
        if f["geometry"]["type"] == "Polygon":
            polys = [polys]
        for poly in polys:
            ring = np.array(poly[0])
            patches.append(Polygon(ring, closed=True))
            colors.append(vals.get(fips, np.nan))
        ring = np.array(polys[0][0])
        centers[fips] = ring.mean(axis=0)
    cmap = cmap.copy()
    cmap.set_bad("#d9d9d9")  # counties with no value draw light gray, explained by `note`
    pc = PatchCollection(patches, cmap=cmap, norm=norm, edgecolor="white", linewidth=0.8)
    pc.set_array(np.array(colors, dtype=float))
    ax.add_collection(pc)
    ax.autoscale_view()
    ax.set_aspect(1.3)
    ax.axis("off")
    v = vals.dropna()
    for fips in list(v.sort_values(ascending=False).index[:label_top]) + list(v.sort_values().index[:2]):
        x, y = centers[fips]
        ax.annotate(f"{names[fips]}\n{fmt.format(vals[fips])}", (x, y), ha="center", va="center", fontsize=7.5,
                    color=TEXT, fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
    cb = fig.colorbar(pc, ax=ax, orientation="horizontal", fraction=0.04, pad=0.02, aspect=40)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=8, colors=MUTED)
    fig.text(0.05, 0.95, title, fontsize=14, fontweight="bold", color=TEXT)
    fig.text(0.05, 0.915, subtitle, fontsize=9.5, color=MUTED)
    if note:
        fig.text(0.05, 0.89, note, fontsize=9, color=MUTED)
    fig.text(0.05, 0.03, "Source: BLS QCEW, LAUS and ECEC. Analysis by Mark Damoc.", fontsize=7.5, color=MUTED)
    fig.savefig(OUT / fname, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    m = pd.read_csv(PROC / "county_metrics.csv", dtype={"area_fips": str})
    sec = pd.read_csv(PROC / "county_sectors.csv", dtype={"area_fips": str})
    trend = pd.read_csv(PROC / "county_trend.csv", dtype={"area_fips": str})
    ecec = pd.read_csv(RAW / "ecec_private_industry_2026q2.csv")
    own = pd.read_csv(RAW / "ecec_ownership_2026q2.csv").set_index("component")

    # 1-3: maps
    choropleth(m, "vitality_index", "Economic Vitality Index by county (Pennsylvania = 100)",
               "Average of four pillars: pay, unemployment, job growth since 2019, and estimated employer benefits",
               "1_vitality_map.png", cmap=DIV, norm=TwoSlopeNorm(100, 78, 118))
    choropleth(m, "est_total_benefits_hr", "Estimated employer benefits cost per hour worked, 2026",
               "Private-sector industry mix x ECEC benefit costs, scaled to the Middle Atlantic region",
               "2_benefits_map.png", fmt="${:.2f}")
    m["job_growth_pct"] = 100 * m["job_growth_2019_2024"]
    choropleth(m, "job_growth_pct", "Job growth, 2019 to 2024 (%)",
               "Total covered employment, annual averages. Red counties have not recovered their pre-pandemic job count",
               "3_job_growth_map.png", cmap=DIV, norm=TwoSlopeNorm(0, -14, 8), fmt="{:+.1f}%")

    # 4: benefits by industry (the original project, refreshed with 2026 data)
    rows = ["Utilities industry", "Information industry", "Finance and insurance industry",
            "Professional, scientific, and technical services industry", "Manufacturing industry",
            "Construction industry", "Health care and social assistance industry",
            "Transportation and warehousing industry", "Educational services industry",
            "Administrative and waste services industry", "Retail trade industry",
            "Leisure and hospitality industry"]
    e = ecec.set_index("industry").loc[rows].sort_values("total_benefits")
    labels = [r.replace(" industry", "").replace("Professional, scientific, and technical services", "Professional & technical")
              .replace("Administrative and waste services", "Admin & waste services") for r in e.index]
    comps = [("insurance", "Insurance", BLUE), ("retirement", "Retirement", ORANGE),
             ("paid_leave", "Paid leave", AQUA), ("legally_required", "Legally required", "#f2a600"),
             ("supplemental_pay", "Supplemental pay", GRAY)]
    fig, ax = plt.subplots(figsize=(10, 6))
    left = np.zeros(len(e))
    for c, lab, col in comps:
        ax.barh(labels, e[c], left=left, color=col, label=lab, height=0.68, edgecolor="white", linewidth=1.5)
        left += e[c].to_numpy()
    for i, v in enumerate(e["total_benefits"]):
        ax.text(v + 0.3, i, f"${v:.2f}", va="center", fontsize=8.5, color=TEXT)
    ax.set_xlabel("Employer cost per hour worked ($), private industry, June 2026")
    ax.legend(ncol=5, frameon=False, loc="upper left", bbox_to_anchor=(0, 1.08), fontsize=8.5)
    ax.grid(axis="x", color=GRID)
    ax.set_axisbelow(True)
    fig.suptitle("Utilities workers get 7.8x the benefits of leisure & hospitality workers",
                 x=0.02, ha="left", fontweight="bold", fontsize=13, y=1.0)
    fig.savefig(OUT / "4_benefits_by_industry.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)

    # 5: pay vs benefits scatter, 3 highlighted archetypes
    hl = {"Knowledge & finance": BLUE, "Manufacturing": ORANGE, "Tourism & hospitality": AQUA}
    fig, ax = plt.subplots(figsize=(10, 6))
    good = m[m["data_quality"] == "Good"]
    for arch, g in good.groupby("archetype"):
        col = hl.get(arch, GRAY)
        ax.scatter(g["avg_annual_pay_2024"] / 1000, g["est_total_benefits_hr"], s=np.sqrt(g["employment_2024"]) / 2.2,
                   color=col, alpha=0.85 if arch in hl else 0.5, edgecolor="white", linewidth=1.5,
                   label=arch if arch in hl else None, zorder=3 if arch in hl else 2)
    ax.scatter([], [], color=GRAY, label="Other archetypes")
    for c in ["Chester", "Montgomery", "Philadelphia", "Allegheny", "Pike", "Monroe", "Elk", "Lancaster"]:
        r = good[good["county"] == c].iloc[0]
        ax.annotate(c, (r["avg_annual_pay_2024"] / 1000, r["est_total_benefits_hr"]), xytext=(6, 4),
                    textcoords="offset points", fontsize=8, color=TEXT)
    ax.set_xlabel("Average annual pay, 2024 ($ thousands)")
    ax.set_ylabel("Est. employer benefits, $ per hour")
    ax.grid(color=GRID)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=8.5, loc="lower right")
    ax.set_title("High-pay counties also carry the richest benefit packages\n", loc="left")
    fig.text(0.125, 0.9, "Bubble size = total employment. Counties with limited BLS data are excluded.",
             fontsize=9, color=MUTED)
    fig.savefig(OUT / "5_pay_vs_benefits.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)

    # 6: employment trend by archetype (indexed 2019 = 100)
    hl_trend = {"Knowledge & finance": BLUE, "Energy & natural resources": ORANGE, "Manufacturing": AQUA}
    t = trend[trend["area_fips"] != "42000"].merge(m[["area_fips", "archetype"]], on="area_fips")
    agg = t.groupby(["archetype", "year"])["annual_avg_emplvl"].sum().unstack(0)
    agg = 100 * agg / agg.loc[2019]
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ends = agg.loc[2024].sort_values()
    ypos = ends.copy()
    for i in range(1, len(ypos)):  # nudge end labels apart so they don't collide
        ypos.iloc[i] = max(ypos.iloc[i], ypos.iloc[i - 1] + 0.75)
    for arch in ypos.index:  # keep labels off the dotted 2019 = 100 reference line
        if abs(ypos[arch] - 100) < 0.3:
            ypos[arch] = 100.3 if ypos[arch] >= 100 else 99.7
    for arch in agg.columns:
        on = arch in hl_trend
        ax.plot(agg.index, agg[arch], color=hl_trend.get(arch, GRAY), lw=2.4 if on else 1.4, alpha=1 if on else 0.7)
        ax.text(2024.15, ypos[arch], f"{arch} ({agg[arch].iloc[-1]:.1f})", va="center", fontsize=8,
                color=TEXT if on else MUTED, fontweight="bold" if on else "normal")
    ax.axhline(100, color=MUTED, lw=0.8, ls=":")
    ax.set_xlim(2014, 2027.8)
    ax.set_xticks(range(2014, 2025, 2))
    ax.set_ylabel("Employment index (2019 = 100)")
    ax.grid(axis="y", color=GRID)
    below = ends[ends < 99.95]
    assert set(below.index) == set(hl_trend), "highlighted archetypes should be the ones still below 2019"
    n_mfg = int((m["archetype"] == "Manufacturing").sum())
    ax.set_title("Manufacturing, knowledge and energy counties still have fewer jobs than in 2019\n", loc="left")
    ax.text(0, 1.02, f"{len(below)} of {len(ends)} county types are below 2019, including manufacturing, the largest "
            f"({n_mfg} counties). Jobs summed across each type, 2019 = 100",
            transform=ax.transAxes, fontsize=8.5, color=MUTED)
    fig.savefig(OUT / "6_recovery_by_archetype.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)

    # 7: public vs private
    comp = ["Paid leave", "Supplemental pay", "Insurance", "Retirement and savings", "Legally required benefits"]
    fig, ax = plt.subplots(figsize=(10, 4.6))
    y = np.arange(len(comp))
    ax.barh(y + 0.2, own.loc[comp, "private_industry"], height=0.38, color=BLUE, label="Private industry", edgecolor="white")
    ax.barh(y - 0.2, own.loc[comp, "state_local_government"], height=0.38, color=ORANGE,
            label="State & local government", edgecolor="white")
    for i, c in enumerate(comp):
        ax.text(own.loc[c, "private_industry"] + 0.1, i + 0.2, f"${own.loc[c, 'private_industry']:.2f}", va="center", fontsize=8)
        ax.text(own.loc[c, "state_local_government"] + 0.1, i - 0.2, f"${own.loc[c, 'state_local_government']:.2f}",
                va="center", fontsize=8)
    ax.set_yticks(y, comp)
    ax.invert_yaxis()
    ax.set_xlabel("Employer cost per hour worked ($), June 2026")
    ax.legend(frameon=False, loc="lower right")
    ax.grid(axis="x", color=GRID)
    ax.set_axisbelow(True)
    prem = own.loc["Total benefits", "state_local_government"] / own.loc["Total benefits", "private_industry"] - 1
    ax.set_title(f"Government benefits run {prem:.0%} richer, mostly from pensions and insurance\n", loc="left")
    ax.text(0, 1.02, f"Total benefits: \\${own.loc['Total benefits', 'state_local_government']:.2f} vs "
            f"\\${own.loc['Total benefits', 'private_industry']:.2f} per hour. The five components add to the total "
            "(insurance is mostly health)", transform=ax.transAxes, fontsize=8.5, color=MUTED)
    fig.savefig(OUT / "7_public_vs_private.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)

    # ---------- headline numbers ----------
    st = trend[trend["area_fips"] == "42000"].set_index("year")
    pa_jobs = st.loc[2024, "annual_avg_emplvl"] / st.loc[2019, "annual_avg_emplvl"] - 1
    below = (m["job_growth_2019_2024"] < 0).sum()
    below_emp = m.loc[m["job_growth_2019_2024"] < 0, "employment_2024"].sum() / m["employment_2024"].sum()
    real = (1 + st.loc[2024, "avg_annual_pay"] / st.loc[2019, "avg_annual_pay"] - 1) * 255.657 / 313.689 - 1
    top5 = m.nsmallest(5, "vitality_rank")["county"].tolist()
    bot5 = m.nlargest(5, "vitality_rank")["county"].tolist()
    ben = m[m["data_quality"] == "Good"]
    r_pay_ben = np.corrcoef(ben["avg_annual_pay_2024"], ben["est_total_benefits_hr"])[0, 1]
    gap = ben["est_total_benefits_hr"].max() - ben["est_total_benefits_hr"].min()
    sec_g = sec.dropna(subset=["emp_2019", "emp_2024"]).groupby("sector")[["emp_2019", "emp_2024"]].sum()
    sec_g["chg"] = sec_g["emp_2024"] - sec_g["emp_2019"]
    hc_share_of_growth = sec_g.loc["Health care & social assistance", "chg"] / sec_g.loc[sec_g["chg"] > 0, "chg"].sum()
    findings = {
        "pa_jobs_2019_2024": pa_jobs, "counties_below_2019": int(below), "emp_share_below_2019": below_emp,
        "pa_real_pay_growth": real, "top5": top5, "bottom5": bot5, "corr_pay_benefits": r_pay_ben,
        "benefits_gap_hr": gap, "benefits_max": ben.loc[ben["est_total_benefits_hr"].idxmax(), "county"],
        "benefits_min": ben.loc[ben["est_total_benefits_hr"].idxmin(), "county"],
        "healthcare_share_of_job_gains": hc_share_of_growth,
        "sector_change": sec_g["chg"].sort_values().to_dict(),
        "archetype_counts": m["archetype"].value_counts().to_dict(),
        "archetype_recovery_2024": agg.loc[2024].round(1).to_dict(),
    }
    (OUT / "findings.json").write_text(json.dumps(findings, indent=2, default=str))
    print(json.dumps(findings, indent=2, default=str))


if __name__ == "__main__":
    main()
