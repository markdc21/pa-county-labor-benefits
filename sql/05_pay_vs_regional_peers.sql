-- Each county's pay against the average of other counties in the same archetype
-- (a peer benchmark, as used in site-selection and compensation studies).
SELECT
    county,
    archetype,
    avg_annual_pay_2024,
    ROUND(AVG(avg_annual_pay_2024) OVER w, 0)                         AS archetype_avg_pay,
    ROUND(100.0 * (avg_annual_pay_2024 / AVG(avg_annual_pay_2024) OVER w - 1), 1) AS pct_vs_peers,
    NTILE(4) OVER (ORDER BY avg_annual_pay_2024 DESC)                 AS statewide_pay_quartile
FROM county_metrics
WINDOW w AS (PARTITION BY archetype)
ORDER BY pct_vs_peers DESC;
