"""Build the interactive web dashboard (docs/index.html, served by GitHub Pages).

A companion to the Tableau Public workbook: same data, same KPIs, viewable by anyone
with the link and no Tableau account.
"""
import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

ROOT = Path(__file__).resolve().parents[1]
m = pd.read_csv(ROOT / "data/processed/county_metrics.csv", dtype={"area_fips": str})
m = m.merge(pd.read_csv(ROOT / "data/processed/county_shift_share.csv", dtype={"area_fips": str})
            [["area_fips", "competitive_effect_pct"]], on="area_fips", how="left")
m = m.merge(pd.read_csv(ROOT / "data/processed/county_pay_premium.csv", dtype={"area_fips": str})
            [["area_fips", "pay_premium_pct"]], on="area_fips", how="left")
f = json.loads((ROOT / "output/findings.json").read_text())
geo = json.loads((ROOT / "data/raw/pa_counties.geojson").read_text())

METRICS = [
    ("vitality_index", "Economic Vitality Index (PA = 100)", "{:.1f}", "RdBu"),
    ("est_total_benefits_hr", "Est. employer benefits, $/hour", "${:.2f}", "Blues"),
    ("avg_annual_pay_2024", "Average annual pay, 2024", "${:,.0f}", "Blues"),
    ("job_growth_2019_2024", "Job growth 2019-2024", "{:+.1%}", "RdBu"),
    ("pay_growth_real_2019_2024", "Real pay growth 2019-2024", "{:+.1%}", "RdBu"),
    ("unemp_rate_2024_avg", "Unemployment rate, 2024 avg (%)", "{:.1f}%", "Reds"),
    ("healthcare_share", "Health care share of private jobs", "{:.1%}", "Blues"),
    ("manufacturing_share", "Manufacturing share of private jobs", "{:.1%}", "Blues"),
    ("competitive_effect_pct", "Shift-share competitive effect, % of 2019 jobs", "{:+.1f}%", "RdBu"),
    ("pay_premium_pct", "Pay premium vs industry-mix prediction (%)", "{:+.0f}%", "RdBu"),
]

hover = (m["county"] + " County<br>Archetype: " + m["archetype"]
         + "<br>Vitality index: " + m["vitality_index"].round(1).astype(str) + " (rank " + m["vitality_rank"].astype(str) + "/67)"
         + "<br>Avg pay: $" + m["avg_annual_pay_2024"].map("{:,.0f}".format)
         + "<br>Est. benefits: $" + m["est_total_benefits_hr"].map("{:.2f}".format) + "/hr"
         + "<br>Jobs vs 2019: " + m["job_growth_2019_2024"].map("{:+.1%}".format)
         + "<br>Unemployment: " + m["unemp_rate_2024_avg"].map("{:.1f}%".format)
         + "<br>Top specialization: " + m["top_specialization"].fillna("n/a")
         + "<br>Data quality: " + m["data_quality"])

fig = go.Figure()
for i, (col, label, fmt, scale) in enumerate(METRICS):
    kw = {}
    if scale == "RdBu":
        mid = 100 if col == "vitality_index" else 0
        kw = dict(zmid=mid)
    fig.add_trace(go.Choropleth(
        geojson=geo, locations=m["area_fips"], z=m[col], colorscale=scale, reversescale=(scale == "Reds" and False),
        marker_line_color="white", marker_line_width=0.8, text=hover, hoverinfo="text",
        colorbar=dict(title=dict(text=label, side="right"), thickness=12, len=0.8), visible=(i == 0), **kw))

buttons = [dict(label=lab, method="update",
                args=[{"visible": [j == i for j in range(len(METRICS))]}, {"title.text": lab}])
           for i, (_, lab, _, _) in enumerate(METRICS)]
fig.update_geos(fitbounds="locations", visible=False)
fig.update_layout(
    title=dict(text=METRICS[0][1], x=0.01, font=dict(size=18)),
    updatemenus=[dict(buttons=buttons, direction="down", x=0.01, y=1.08, xanchor="left", showactive=True)],
    margin=dict(l=10, r=10, t=90, b=10), height=560, font=dict(family="Inter, Arial", color="#191919"),
)

table = m.sort_values("vitality_rank")[["vitality_rank", "county", "archetype", "vitality_index", "avg_annual_pay_2024",
                                         "est_total_benefits_hr", "job_growth_2019_2024", "unemp_rate_2024_avg",
                                         "top_specialization", "data_quality"]]
rows = "\n".join(
    f"<tr><td>{r.vitality_rank}</td><td>{r.county}</td><td>{r.archetype}</td><td>{r.vitality_index:.1f}</td>"
    f"<td>${r.avg_annual_pay_2024:,.0f}</td><td>${r.est_total_benefits_hr:.2f}</td><td>{r.job_growth_2019_2024:+.1%}</td>"
    f"<td>{r.unemp_rate_2024_avg:.1f}%</td><td>{r.top_specialization if isinstance(r.top_specialization, str) else ''}</td>"
    f"<td>{'' if r.data_quality == 'Good' else 'Limited'}</td></tr>" for r in table.itertuples())

html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Pennsylvania Jobs, Pay &amp; Benefits Atlas</title>
<style>
body{{font-family:Inter,Arial,sans-serif;margin:0;color:#191919;background:#fafafa}}
header{{background:#0e3d7e;color:#fff;padding:28px 32px}} header h1{{margin:0 0 6px;font-size:26px}}
header p{{margin:0;opacity:.85}} main{{max-width:1150px;margin:0 auto;padding:24px}}
.kpis{{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:20px}}
.kpi{{background:#fff;border:1px solid #e6e6e6;border-radius:10px;padding:16px}}
.kpi b{{display:block;font-size:26px;margin-top:4px}} .kpi span{{color:#666;font-size:13px}}
.card{{background:#fff;border:1px solid #e6e6e6;border-radius:10px;padding:12px;margin-bottom:20px}}
table{{border-collapse:collapse;width:100%;font-size:13px}} th,td{{padding:6px 8px;border-bottom:1px solid #eee;text-align:left}}
th{{position:sticky;top:0;background:#f3f6fb;cursor:pointer}} .scroll{{max-height:460px;overflow:auto}}
footer{{color:#666;font-size:12px;padding:0 24px 30px;max-width:1150px;margin:0 auto}}
@media(max-width:800px){{.kpis{{grid-template-columns:repeat(2,1fr)}}}}
</style></head><body>
<header><h1>Pennsylvania Jobs, Pay &amp; Benefits Atlas</h1>
<p>All 67 counties &middot; BLS QCEW 2014-2024, LAUS 2024, ECEC June 2026 &middot; by Mark Damoc</p></header>
<main>
<div class="kpis">
<div class="kpi"><span>Statewide jobs vs 2019</span><b>{f["pa_jobs_2019_2024"]:+.1%}</b></div>
<div class="kpi"><span>Counties still below 2019 jobs</span><b>{f["counties_below_2019"]} of 67</b></div>
<div class="kpi"><span>Real pay growth 2019-2024</span><b>{f["pa_real_pay_growth"]:+.1%}</b></div>
<div class="kpi"><span>Benefits gap, top vs bottom county</span><b>${f["benefits_gap_hr"]:.2f}/hr</b></div>
</div>
<div class="card">{fig.to_html(full_html=False, include_plotlyjs="cdn")}</div>
<div class="card"><h3 style="margin:6px 8px">County scorecard (click a header to sort)</h3><div class="scroll"><table id="t">
<thead><tr><th>Rank</th><th>County</th><th>Archetype</th><th>Vitality</th><th>Avg pay</th><th>Benefits $/hr</th>
<th>Jobs vs 2019</th><th>Unemp.</th><th>Top specialization</th><th>Data</th></tr></thead><tbody>
{rows}
</tbody></table></div></div>
</main>
<footer>Benefits per hour are modelled: national ECEC industry costs weighted by each county's private-sector job mix and
scaled to Middle Atlantic levels. "Limited" marks counties where BLS suppressed more than 25% of private jobs.
Code and method: <a href="https://github.com/markdc21/pa-county-labor-benefits">github.com/markdc21/pa-county-labor-benefits</a></footer>
<script>
document.querySelectorAll('#t th').forEach((th,i)=>th.onclick=()=>{{const tb=document.querySelector('#t tbody');
const rows=[...tb.rows];const num=s=>parseFloat(s.replace(/[$,%+]/g,''));const asc=th.dataset.asc!=='1';th.dataset.asc=asc?'1':'0';
rows.sort((a,b)=>{{const x=a.cells[i].innerText,y=b.cells[i].innerText;const nx=num(x),ny=num(y);
const r=(!isNaN(nx)&&!isNaN(ny))?nx-ny:x.localeCompare(y);return asc?r:-r}});rows.forEach(r=>tb.appendChild(r))}});
</script></body></html>"""
(ROOT / "docs").mkdir(exist_ok=True)
(ROOT / "docs/index.html").write_text(html)
print("wrote docs/index.html")
