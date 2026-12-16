-- County ranking with each pillar's contribution, and rank within archetype.
SELECT
    vitality_rank,
    county,
    archetype,
    ROUND(vitality_index, 1)                         AS vitality_index,
    ROUND(idx_pay, 1)                                AS pay_pillar,
    ROUND(idx_unemployment, 1)                       AS unemployment_pillar,
    ROUND(idx_job_growth, 1)                         AS job_growth_pillar,
    ROUND(idx_benefits, 1)                           AS benefits_pillar,
    RANK() OVER (PARTITION BY archetype ORDER BY vitality_index DESC) AS rank_in_archetype,
    -- which pillar pulls the county down the most
    CASE LEAST(idx_pay, idx_unemployment, idx_job_growth, idx_benefits)
        WHEN idx_pay THEN 'Pay'
        WHEN idx_unemployment THEN 'Unemployment'
        WHEN idx_job_growth THEN 'Job growth'
        ELSE 'Benefits'
    END                                              AS weakest_pillar
FROM county_metrics
ORDER BY vitality_rank;
