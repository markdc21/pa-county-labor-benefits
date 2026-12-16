-- Statewide private job change by sector, 2019 to 2024, using only county-sector cells
-- that BLS disclosed in both years so the comparison is like for like.
WITH matched AS (
    SELECT sector, emp_2019, emp_2024
    FROM county_sectors
    WHERE emp_2019 IS NOT NULL AND emp_2024 IS NOT NULL
),
by_sector AS (
    SELECT sector,
           SUM(emp_2019) AS jobs_2019,
           SUM(emp_2024) AS jobs_2024,
           SUM(emp_2024) - SUM(emp_2019) AS change
    FROM matched
    GROUP BY sector
)
SELECT
    sector,
    jobs_2019,
    jobs_2024,
    change,
    ROUND(100.0 * (jobs_2024 / jobs_2019 - 1), 1) AS pct_change,
    -- share of all gains (for growing sectors) or of all losses (for shrinking ones)
    ROUND(100.0 * change / SUM(change) OVER (PARTITION BY change > 0), 1) AS share_of_gains_or_losses
FROM by_sector
ORDER BY change DESC;
