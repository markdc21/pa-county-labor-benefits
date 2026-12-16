# Tableau dashboard: build guide

The three CSVs in this folder are ready for Tableau Public (free). Each has a `county` and a `state` column, so Tableau places every county on the map with no shapefile.

| File | Grain | Use |
|---|---|---|
| `county_metrics.csv` | 1 row per county (67) | Map, KPI tiles, scorecard |
| `county_sectors.csv` | 1 row per county × industry | Industry drill-down |
| `county_trend.csv` | 1 row per county × year, 2014–2024 | Recovery trend line |

## 1. Connect

1. Open Tableau Public and connect to **Text file** → `county_metrics.csv`.
2. Add `county_sectors.csv` and `county_trend.csv` as **related tables** (relationship on `area_fips`).
3. In the data pane, set `county` → Geographic Role → **County** and `state` → **State/Province**. Set `area_fips` to a string.

## 2. Calculated fields

```
// Metric switcher: create a string parameter [Metric] with these values
CASE [Metric]
  WHEN "Vitality Index" THEN [vitality_index]
  WHEN "Benefits $/hr" THEN [est_total_benefits_hr]
  WHEN "Average pay" THEN [avg_annual_pay_2024]
  WHEN "Job growth since 2019" THEN [job_growth_2019_2024]
  WHEN "Unemployment" THEN [unemp_rate_2024_avg]
END

// Above or below state benchmark
IF [vitality_index] >= 100 THEN "Above PA" ELSE "Below PA" END

// Benefits as % of total compensation
[est_total_benefits_hr] / [est_total_comp_hr]
```

## 3. Sheets

1. **Map.** Drag `county` to the view. Put `Selected Metric` on Color, using a diverging Red-Blue palette centered at 100 for the index (0 for growth). Add `vitality_rank`, `archetype` and `top_specialization` to the tooltip.
2. **KPI tiles.** Four text sheets: statewide jobs vs 2019 (+1.6%), counties below 2019 (44 of 67), real pay growth (+1.7%), benefits gap ($6.98/hr).
3. **Scorecard.** `county` on rows, sorted by `vitality_rank`, with the four pillar scores (`idx_pay`, `idx_unemployment`, `idx_job_growth`, `idx_benefits`) as a highlight table.
4. **Recovery trend.** From `county_trend`: `year` on Columns, `emp_index_2019_100` on Rows, `archetype` on Color. Add a reference line at 100.
5. **Industry drill-down.** From `county_sectors`: `sector` on Rows, `emp_2024` on Columns, `lq_emp_2024` on Color, filtered by the county selected on the map.
6. **Pay vs benefits scatter.** `avg_annual_pay_2024` vs `est_total_benefits_hr`, size by `employment_2024`, color by `archetype`, filtered to `data_quality = Good`.

## 4. Dashboard layout (1200 × 900)

```
+------------------------------------------------------------+
| Title + Metric parameter control + Archetype filter        |
+--------------+--------------+--------------+---------------+
|  KPI tile    |  KPI tile    |  KPI tile    |  KPI tile     |
+--------------+--------------+--------------+---------------+
|            Map (60%)               |  Scorecard (40%)      |
+------------------------------------+-----------------------+
|  Recovery trend (50%)              |  Industry drill-down  |
+------------------------------------+-----------------------+
```

Add a **Filter action**: selecting a county on the map filters the scorecard, trend and industry sheets.

## 5. Publish

File → Save to Tableau Public. Then paste the public URL into the main README under **Dashboard**.
