-- Zippto Night Owl - answer queries
-- Run after analyze.py creates these tables from the cleaned and audit CSVs:
--   cleaned_orders          : unique, non-test, delivered orders with linked refunds
--   raw_order_audit         : raw rows with normalized city and IST timestamps
--   experiment_assignment   : all 42,000 assigned customers (including zero buyers)
--
-- The queries use SQLite-compatible SQL and also work in DuckDB.

-- Q1. Delivered orders after cleaning (all 16 weeks).
SELECT COUNT(*) AS cleaned_delivered_orders
FROM cleaned_orders;

-- Q2. Net GMV by city since launch, ranked.
SELECT city_clean AS city,
       SUM(gmv) AS gross_gmv,
       SUM(refund_gmv) AS refunded_gmv,
       SUM(net_gmv) AS net_gmv
FROM cleaned_orders
WHERE since_launch = 1
GROUP BY city_clean
ORDER BY net_gmv DESC;

-- Q3. Share of since-launch orders that are night orders.
SELECT 100.0 * SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END)
       / COUNT(*) AS night_order_share_pct
FROM cleaned_orders
WHERE since_launch = 1;

-- Q4. Average order value (GMV), night versus day.
SELECT CASE WHEN is_night = 1 THEN 'Night' ELSE 'Day' END AS period,
       AVG(gmv) AS average_order_value
FROM cleaned_orders
WHERE since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC;

-- Q5. On-time delivery percentage (delivered within promised minutes).
SELECT CASE WHEN is_night = 1 THEN 'Night' ELSE 'Day' END AS period,
       100.0 * AVG(CASE WHEN delivered_minutes <= promised_minutes
                        THEN 1.0 ELSE 0.0 END) AS on_time_pct
FROM cleaned_orders
WHERE since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC;

-- Q6. Contribution margin per order, night versus day.
-- cm_after_store_as_spec already subtracts rider, packaging and the allocated
-- share of the fixed night store cost (from the specified cost-sheet formula).
SELECT CASE WHEN is_night = 1 THEN 'Night' ELSE 'Day' END AS period,
       AVG(cm_after_store_as_spec) AS contribution_margin_per_order
FROM cleaned_orders
WHERE since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC;

-- Q7. City with the most negative night contribution margin per order.
SELECT city_clean AS city,
       COUNT(*) AS night_orders,
       AVG(cm_after_store_as_spec) AS night_margin_per_order
FROM cleaned_orders
WHERE since_launch = 1 AND is_night = 1
GROUP BY city_clean
ORDER BY night_margin_per_order ASC;

-- Q8. Night repeat rate: customers with 2+ night orders / customers with 1+.
WITH night_customer_orders AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM cleaned_orders
    WHERE since_launch = 1 AND is_night = 1
    GROUP BY customer_id
)
SELECT 100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END)
       / COUNT(*) AS night_repeat_rate_pct,
       COUNT(*) AS customers_with_one_or_more_night_orders
FROM night_customer_orders;

-- Q9. Refund rate (refunded GMV / GMV), night versus day.
SELECT CASE WHEN is_night = 1 THEN 'Night' ELSE 'Day' END AS period,
       SUM(refund_gmv) AS refunded_gmv,
       SUM(gmv) AS gross_gmv,
       100.0 * SUM(refund_gmv) / SUM(gmv) AS refund_rate_pct
FROM cleaned_orders
WHERE since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC;

-- Q10. Duplicate order rows removed after city/time normalization.
-- The audit table has one row per original raw row. Count all extra rows per ID.
SELECT SUM(row_count - 1) AS duplicate_rows_removed
FROM (
    SELECT order_id, COUNT(*) AS row_count
    FROM raw_order_audit
    GROUP BY order_id
    HAVING COUNT(*) > 1
);

-- Q11. Number of raw rows stamped in UTC.
SELECT COUNT(*) AS raw_utc_rows
FROM raw_order_audit
WHERE is_utc = 1;

-- Q12. Night orders per assigned user and relative lift.
-- LEFT JOIN is essential: assigned customers with zero night orders stay in the denominator.
WITH user_night_orders AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM cleaned_orders
    WHERE since_launch = 1 AND is_night = 1
    GROUP BY customer_id
), per_group AS (
    SELECT a.experiment_group,
           COUNT(*) AS assigned_users,
           SUM(COALESCE(n.night_orders, 0)) AS night_orders,
           1.0 * SUM(COALESCE(n.night_orders, 0)) / COUNT(*) AS night_orders_per_user
    FROM experiment_assignment a
    LEFT JOIN user_night_orders n ON n.customer_id = a.customer_id
    GROUP BY a.experiment_group
)
SELECT experiment_group, assigned_users, night_orders, night_orders_per_user,
       100.0 * (
          (SELECT night_orders_per_user FROM per_group WHERE experiment_group = 'free_delivery')
          / (SELECT night_orders_per_user FROM per_group WHERE experiment_group = 'control') - 1
       ) AS lift_pct
FROM per_group;

-- Supporting M2: hour-level unit economics.
SELECT hour,
       COUNT(*) AS orders,
       AVG(variable_cm_as_spec) AS average_variable_margin,
       SUM(store_cost_alloc) AS allocated_store_cost,
       AVG(cm_after_store_as_spec) AS contribution_margin_per_order
FROM cleaned_orders
WHERE since_launch = 1
GROUP BY hour
ORDER BY hour;

-- Supporting M2: city x hour unit economics.
SELECT city_clean AS city, hour,
       COUNT(*) AS orders,
       AVG(variable_cm_as_spec) AS average_variable_margin,
       SUM(store_cost_alloc) AS allocated_store_cost,
       AVG(cm_after_store_as_spec) AS contribution_margin_per_order
FROM cleaned_orders
WHERE since_launch = 1
GROUP BY city_clean, hour
ORDER BY city_clean, hour;