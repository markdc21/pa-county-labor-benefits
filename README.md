# Pennsylvania Jobs, Pay & Benefits Atlas

Where in Pennsylvania do jobs pay well, come with strong benefits, and keep growing? This project combines four Bureau of Labor Statistics datasets to score all 67 Pennsylvania counties, map the results, and explain the differences.

![Pipeline](https://github.com/markdc21/pa-county-labor-benefits/actions/workflows/ci.yml/badge.svg) · **Interactive dashboard:** [markdc21.github.io/pa-county-labor-benefits](https://markdc21.github.io/pa-county-labor-benefits/) · **Tableau Public:** [PA County Labor Atlas](https://public.tableau.com/views/PennsylvaniaCountyLaborAtlas/PACountyLaborAtlas)

![Economic Vitality Index map](output/1_vitality_map.png)

**Contents:** [Origin](#origin) · [Summary](#summary) · [Key findings](#key-findings) · [Charts](#charts) · [Advanced analysis](#advanced-analysis) · [SQL](#sql-layer) · [Dashboard](#dashboard) · [Method](#method) · [Data checks](#data-checks-and-limitations) · [How to run](#how-to-run)

## Origin

This project started with my internship at Segal, where I researched faculty benefits programs across more than 50 colleges and universities. Seeing how much benefit packages varied from one employer to the next made me curious about the same question across Pennsylvania: which counties offer the richest benefits, which offer the least, and why. My first version analyzed BLS benefit costs by industry. This version takes it down to all 67 counties.

**The answer, in short:** the BLS does not publish benefit costs by county, so I estimated them from each county's industry mix. On that estimate, Chester ($19.17 an hour), Fulton, Montgomery, Cameron and Northumberland have the richest benefits, and Pike ($12.19), Monroe, Snyder, Carbon and Wayne the leanest. Because the estimate is built from industry mix, the ranking tells you which counties are made up of high-benefit industries (finance, professional services, manufacturing) versus low-benefit ones (tourism and food service). It does not capture two employers in the same industry paying differently.

## Summary

**Purpose.** Employers, benefits consultants and economic development teams all ask the same question about a region: what does the labor market look like there, and what does it cost to compete for workers? Public data answers parts of that question, but in separate places. The BLS reports wages and jobs by county (QCEW), unemployment by county (LAUS), and benefit costs only nationally and by region (ECEC). This project joins them into one county scorecard.

**Approach.** I pulled 2014 to 2024 employment and pay for every county, private-sector jobs by industry, 2024 unemployment rates, and the June 2026 ECEC benefit cost tables. Because the BLS does not publish benefit costs by county, I built a model that weights each industry's benefit cost by how many people that industry employs in each county, then scales it to the Middle Atlantic region. The four measures (pay, unemployment, job growth and benefits) are combined into an Economic Vitality Index where Pennsylvania equals 100, similar in spirit to the North Carolina Department of Commerce's county tier rankings.

**Findings.** Pennsylvania has more jobs than before the pandemic (+1.6%), but 44 of 67 counties, holding 46% of the state's jobs, are still below their 2019 job count, and real pay grew only 1.7% in five years. Health care accounted for roughly 58% of all private job gains. Details are under Key findings below.

**Implications.** For an employer choosing a location, the southeast suburbs (Chester, Montgomery) offer the strongest labor markets but the highest total compensation cost, about $19 per hour in benefits on top of wages. For benefits strategy, tourism-heavy counties (Pike, Monroe, Sullivan) have the leanest estimated benefits, so an employer offering a standard package there would be competing above the local norm. For policymakers, 32 of the 44 counties still below 2019 are manufacturing or energy counties, concentrated in western and northern Pennsylvania.

## Key findings

- **The recovery is uneven.** Statewide jobs are 1.6% above 2019, but 44 counties are still below. Beaver (−13.9%), Cameron (−12.7%) and Potter (−11.5%) lost the most. Pike (+7.9%), Bedford (+7.1%) and Montour (+7.0%) grew the most.
- **Real pay barely moved.** Average pay rose 24.7% in dollars from 2019 to 2024, but prices rose 22.7%, leaving a 1.7% real gain. Real pay fell in 33 of 67 counties, including Sullivan (−10.3%) and Beaver (−10.0%).
- **Health care carried the job market.** Health care and social assistance added about 60,000 private jobs, and transportation and warehousing added 32,000. Administrative services (−32,000), finance and insurance (−32,000) and retail (−23,000) shrank.
- **The richest counties have not fully recovered.** The three knowledge and finance hubs (Allegheny, Chester, Montgomery) pay the most ($83,600 on average) but have 2.3% fewer jobs than in 2019.
- **Benefits differ most by industry.** Utilities workers receive $31.83 an hour in benefits, 7.8 times the $4.08 in leisure and hospitality, with information ($29.82) close behind. At the county level, estimated benefits range from $19.17 an hour in Chester to $12.19 in Pike, a $7 gap.
- **Government jobs carry 83% richer benefits.** State and local government spends $25.78 an hour on benefits versus $14.07 in private industry. Pensions ($8.85 vs $1.57) and insurance ($7.79 vs $3.69, almost all of it health) account for nearly all of the gap.
- **Top and bottom of the index.** Chester (115.5), Montour (112.2), Montgomery (111.9), Cumberland (103.3) and Allegheny (103.1) lead. Sullivan, Forest, Pike, Fayette and Huntingdon trail.

| County archetype | Counties | Jobs (2024) | Avg pay | Est. benefits $/hr | Jobs vs 2019 | Avg index |
|---|---|---|---|---|---|---|
| Knowledge & finance | 3 | 1,427,742 | $83,568 | $18.41 | −2.3% | 110.2 |
| Eds & meds | 6 | 1,199,951 | $77,860 | $17.50 | +0.8% | 96.0 |
| Logistics & distribution | 8 | 789,783 | $60,515 | $16.99 | +0.9% | 94.3 |
| Diversified | 4 | 447,956 | $62,842 | $16.69 | +1.0% | 94.6 |
| Manufacturing | 32 | 1,441,044 | $57,351 | $16.69 | −1.6% | 90.7 |
| Energy & natural resources | 6 | 174,796 | $63,568 | $16.83 | −3.4% | 90.3 |
| Tourism & hospitality | 8 | 222,221 | $54,410 | $14.73 | 0.0% | 85.5 |

## Charts

**Estimated employer benefits cost per hour, by county**

![Benefits map](output/2_benefits_map.png)

**Job growth since 2019: most of the state is still below its pre-pandemic level**

![Job growth map](output/3_job_growth_map.png)

**Benefits by industry (the original question of this project, refreshed with June 2026 data)**

![Benefits by industry](output/4_benefits_by_industry.png)

**Pay and benefits move together** (both reflect industry mix: high-paying industries also carry the costliest benefits)

![Pay vs benefits](output/5_pay_vs_benefits.png)

**Recovery by county archetype**

![Recovery by archetype](output/6_recovery_by_archetype.png)

**Public vs private benefits**

![Public vs private](output/7_public_vs_private.png)

## Advanced analysis

**Shift-share decomposition (2019 to 2024).** Each county's private job change is split into a state effect (growing at the statewide rate), an industry-mix effect (holding fast- or slow-growing sectors) and a competitive effect (its sectors beating or trailing the same sectors statewide). The three parts add up exactly to the actual change. In 82% of counties the competitive effect is larger than the industry-mix effect, so where a county ended up depended more on how its own employers performed than on which industries it had. Pike (+11.3% of 2019 jobs), Bedford (+7.9%) and Mifflin (+5.7%) outperformed. Cameron (−20.3%), Beaver (−15.5%) and Potter (−14.8%) fell furthest behind. The chart shows the top and bottom six among the 60 counties with at least 5,000 private jobs and good BLS coverage, so very small counties like Cameron are left out of it.

![Shift-share](output/9_shift_share.png)

**What drives county pay: regression.** An OLS model of average pay on industry shares and county size (HC3 robust errors, 62 counties with reliable data) explains 69% of the variation in pay. Each extra percentage point of jobs in knowledge and finance sectors adds about $1,030 to a county's average pay, and manufacturing adds about $385, both significant at the 1% level. The model's leftover, the **pay premium**, shows which counties pay more than their industry mix predicts: Wyoming (+40%, home to a large consumer-products plant), Montour (+30%, Geisinger's medical center) and Clinton (+21%). Erie (−16%) and Cambria (−16%) pay the least relative to their mix. Full output: [output/pay_regression.txt](output/pay_regression.txt).

![Regression](output/11_pay_regression.png)

![Pay premium map](output/10_pay_premium_map.png)

**Is the index robust? Monte Carlo sensitivity.** The index weights its four pillars equally, which is a judgment call. I re-ranked every county under 10,000 random weightings. Chester, Montour and Montgomery stay in the top 10 under every one, and Cumberland under 98%. Among the top 15, Philadelphia's rank swings the most (from 4th to 47th), because it is strong on pay and benefits but weak on unemployment.

![Rank sensitivity](output/12_rank_sensitivity.png)

## SQL layer

`src/sql_layer.py` loads the processed tables into a DuckDB database and runs the analyst queries in [`sql/`](sql/), saving each result to `output/sql/`. They use CTEs, window functions (`RANK`, `NTILE`, partitioned averages) and conditional aggregation:

| Query | Question it answers |
|---|---|
| `01_vitality_ranking.sql` | County ranking, each pillar's score, rank within archetype, and the pillar holding each county back |
| `02_sector_job_change.sql` | Which sectors added and lost jobs, using only cells disclosed in both years |
| `03_recovery_timing.sql` | Each county's 2020 drop and the year it got back to its 2019 job count |
| `04_archetype_scorecard.sql` | Employment-weighted pay, benefits, unemployment and growth by archetype |
| `05_pay_vs_regional_peers.sql` | Each county's pay against its archetype peers, and its statewide pay quartile |

## Testing and automation

`tests/test_pipeline.py` has 9 data-quality and method checks, for example: all 67 counties appear exactly once, ECEC components add up to the published totals, modeled benefits stay within the published industry range, and the shift-share parts add up to the actual change. A GitHub Actions workflow rebuilds every output from the raw data and runs the tests on each push. `./run_all.sh --fetch` refreshes the data from the BLS and rebuilds everything.

## Dashboard

Both dashboards cover total compensation cost, labor market tightness, job growth, industry specialization, and the index benchmarked to the state.

- **Web version** (no login): [markdc21.github.io/pa-county-labor-benefits](https://markdc21.github.io/pa-county-labor-benefits/). It has a county map with ten switchable metrics (including the shift-share and pay-premium results), hover details for every county, and a sortable scorecard.
- **Tableau version:** [live on Tableau Public](https://public.tableau.com/views/PennsylvaniaCountyLaborAtlas/PACountyLaborAtlas). The source is [tableau/PA_Atlas.twbx](tableau/PA_Atlas.twbx), a packaged workbook (map, ranking and pay-vs-benefits on one dashboard) that opens in the free Tableau Public app. The folder also has three Tableau-ready CSVs and design notes for an extended four-view layout.

## Method

1. **Data.** All data comes from the BLS (see `src/fetch_bls.py`):
   - QCEW annual averages, 2014 to 2024: employment, establishments and average pay for every county, plus private-sector employment, pay and location quotients by NAICS sector for 2019 and 2024.
   - LAUS: monthly unemployment rate for each county, averaged over 2024, plus the latest month (October 2026).
   - ECEC, June 2026: employer cost per hour worked for wages and five benefit categories, by industry, region and ownership.
2. **Benefits model.** For each county, every private sector's 2024 employment is multiplied by the national ECEC benefit cost for that industry and summed, giving a benefit cost per hour that reflects the county's job mix. Each component is then scaled by the ratio of Middle Atlantic to national costs (for example, insurance ×1.30), since Pennsylvania sits in that region.
3. **Economic Vitality Index.** Four pillars, each scored so that Pennsylvania equals 100, then averaged with equal weights:
   - Pay: county average pay ÷ state average pay
   - Unemployment: state rate ÷ county rate (inverted, so lower unemployment scores higher)
   - Job growth: (1 + county growth since 2019) ÷ (1 + state growth)
   - Benefits: county estimated benefits ÷ state average
4. **Archetypes.** Sectors are grouped into six export clusters (knowledge and finance, eds and meds, manufacturing, logistics, tourism, energy and resources). Each county is labeled by the cluster where its share of jobs most exceeds the statewide share, if the surplus is at least 3 percentage points; otherwise it is "Diversified". I used the surplus rather than the location quotient because a location quotient exaggerates very small sectors (Greene County's few thousand gas jobs give an LQ of 48).
5. **Real pay.** Nominal pay is converted to 2024 dollars with the CPI-U annual average (255.657 in 2019, 313.689 in 2024).

## Data checks and limitations

- Every county appears exactly once per year. The 67 counties add up to 95% to 97% of the statewide job count; the rest are jobs the BLS cannot assign to a county (statewide or unknown location), so statewide figures use the official state total.
- The BLS suppresses a sector when it would reveal a single employer. The model covers at least 75% of private jobs in 62 counties. The other 5 (Forest, Huntingdon, Potter, Sullivan and Union) are flagged "Limited" and excluded from the scatter chart.
- Ownership rows are also suppressed in a few counties (for example state government in Centre County, home of Penn State), so their public-sector share is left blank.
- The benefits estimate captures differences in industry mix only. Two hospitals in different counties are assumed to pay the same benefits, so true local variation is likely wider than shown.
- ECEC figures are for June 2026, while employment weights are 2024 annual averages, the latest full year in QCEW.

## What I would do next

- Replace the industry-mix benefits estimate with employer-level data (for example Form 5500 filings for health and retirement plans) to capture differences within an industry.
- Add 2025 QCEW data when the BLS publishes the annual averages, to see whether the lagging counties are closing the gap.
- Test whether the competitive effect from the shift-share persists: do counties that outperformed in 2019 to 2024 keep outperforming?

## Repository structure

```
data/raw/          BLS extracts as downloaded (December 2026 snapshot)
data/processed/    county_metrics.csv, county_sectors.csv, county_trend.csv
src/fetch_bls.py   downloads fresh data from the BLS
src/build_dataset.py  cleaning, benefits model, index and archetypes
src/analysis.py    charts and headline numbers
src/advanced.py    shift-share, pay regression, index sensitivity (Monte Carlo)
src/sql_layer.py   DuckDB database + analyst queries in sql/
src/dashboard.py   builds the interactive web dashboard (docs/index.html)
src/make_tableau_workbook.py  generates the packaged Tableau workbook (tableau/PA_Atlas.twbx)
sql/               SQL queries (CTEs, window functions)
tests/             pytest data-quality and method tests
.github/workflows/ CI: rebuild everything and run the tests on every push
tableau/           packaged Tableau workbook, Tableau-ready data and design notes
output/            charts and findings.json
```

## How to run

```bash
pip install -r requirements.txt pytest
./run_all.sh            # rebuild every output and run the tests
./run_all.sh --fetch    # same, after downloading fresh BLS data
```

---

Tools: Python (pandas, statsmodels, Matplotlib, Plotly), SQL (DuckDB), Tableau, pytest, GitHub Actions, BLS public APIs.
