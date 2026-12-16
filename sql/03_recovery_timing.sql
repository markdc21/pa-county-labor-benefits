-- For each county: pandemic trough, and the first year employment got back to its 2019 level.
WITH base AS (
    SELECT area_fips, county, year, annual_avg_emplvl AS jobs,
           MAX(CASE WHEN year = 2019 THEN annual_avg_emplvl END) OVER (PARTITION BY area_fips) AS jobs_2019
    FROM county_trend
    WHERE area_fips <> '42000'
),
recovered AS (
    SELECT area_fips, MIN(year) AS recovery_year
    FROM base
    WHERE year > 2020 AND jobs >= jobs_2019
    GROUP BY area_fips
)
SELECT
    b.county,
    ROUND(100.0 * (MIN(b.jobs) FILTER (WHERE b.year = 2020) / MAX(b.jobs_2019) - 1), 1) AS drop_2020_pct,
    COALESCE(CAST(r.recovery_year AS VARCHAR), 'Not yet')                                AS recovered_in,
    ROUND(100.0 * (MAX(b.jobs) FILTER (WHERE b.year = 2024) / MAX(b.jobs_2019) - 1), 1) AS vs_2019_pct
FROM base b
LEFT JOIN recovered r USING (area_fips)
GROUP BY b.county, r.recovery_year
ORDER BY vs_2019_pct, county;
