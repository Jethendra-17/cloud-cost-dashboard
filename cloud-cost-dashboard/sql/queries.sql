-- ============================================================
-- Cloud Cost Analytics — SQL query library
-- Works on SQLite (local demo) and ports cleanly to BigQuery.
-- ============================================================

-- 1. Daily total spend trend
-- name: daily_spend
SELECT
    usage_date,
    ROUND(SUM(net_cost), 2) AS net_cost
FROM billing
GROUP BY usage_date
ORDER BY usage_date;

-- 2. Spend by service (with share of total)
-- name: spend_by_service
SELECT
    service,
    ROUND(SUM(net_cost), 2) AS net_cost,
    ROUND(100.0 * SUM(net_cost) / (SELECT SUM(net_cost) FROM billing), 1) AS pct_of_total
FROM billing
GROUP BY service
ORDER BY net_cost DESC;

-- 3. Spend by project and team
-- name: spend_by_project
SELECT
    project_id,
    team,
    ROUND(SUM(net_cost), 2) AS net_cost
FROM billing
GROUP BY project_id, team
ORDER BY net_cost DESC;

-- 4. Top 10 most expensive SKUs
-- name: top_skus
SELECT
    service,
    sku,
    ROUND(SUM(net_cost), 2) AS net_cost,
    ROUND(SUM(usage_amount), 1) AS total_usage,
    usage_unit
FROM billing
GROUP BY service, sku, usage_unit
ORDER BY net_cost DESC
LIMIT 10;

-- 5. Month-over-month growth using a 7-day moving average
-- name: spend_moving_avg
WITH daily AS (
    SELECT usage_date, SUM(net_cost) AS net_cost
    FROM billing
    GROUP BY usage_date
)
SELECT
    usage_date,
    ROUND(net_cost, 2) AS net_cost,
    ROUND(AVG(net_cost) OVER (
        ORDER BY usage_date
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ), 2) AS moving_avg_7d
FROM daily
ORDER BY usage_date;

-- 6. Cost anomaly detection: days where spend exceeded
--    mean + 2*stddev of the trailing window (flagged as spikes)
-- name: anomalies
WITH daily AS (
    SELECT usage_date, SUM(net_cost) AS net_cost
    FROM billing GROUP BY usage_date
),
stats AS (
    SELECT AVG(net_cost) AS mu, 
           -- SQLite has no STDDEV; compute population stddev manually
           SQRT(AVG(net_cost*net_cost) - AVG(net_cost)*AVG(net_cost)) AS sigma
    FROM daily
)
SELECT
    d.usage_date,
    ROUND(d.net_cost, 2) AS net_cost,
    ROUND(s.mu, 2) AS mean_cost,
    ROUND(s.mu + 2*s.sigma, 2) AS upper_threshold
FROM daily d CROSS JOIN stats s
WHERE d.net_cost > s.mu + 2*s.sigma
ORDER BY d.usage_date;

-- 7. Credits / discounts captured by service
-- name: credits_by_service
SELECT
    service,
    ROUND(SUM(cost), 2) AS gross_cost,
    ROUND(SUM(credits), 2) AS credits,
    ROUND(SUM(net_cost), 2) AS net_cost
FROM billing
GROUP BY service
ORDER BY credits ASC;

-- 8. Regional cost distribution
-- name: spend_by_region
SELECT
    region,
    ROUND(SUM(net_cost), 2) AS net_cost
FROM billing
GROUP BY region
ORDER BY net_cost DESC;
