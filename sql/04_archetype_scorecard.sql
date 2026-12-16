-- Employment-weighted scorecard by county archetype.
SELECT
    archetype,
    COUNT(*)                                                         AS counties,
    SUM(employment_2024)                                             AS jobs_2024,
    ROUND(SUM(avg_annual_pay_2024 * employment_2024) / SUM(employment_2024), 0)  AS avg_pay,
    ROUND(SUM(est_total_benefits_hr * employment_2024) / SUM(employment_2024), 2) AS benefits_per_hr,
    ROUND(SUM(unemp_rate_2024_avg * employment_2024) / SUM(employment_2024), 2)  AS unemployment_rate,
    ROUND(100.0 * (SUM(employment_2024) / SUM(employment_2024 / (1 + job_growth_2019_2024)) - 1), 1) AS jobs_vs_2019_pct,
    ROUND(AVG(vitality_index), 1)                                    AS avg_vitality_index
FROM county_metrics
GROUP BY archetype
ORDER BY avg_vitality_index DESC;
