-- Zippto Night Owl | SQLite-compatible answer queries
-- Tables are created by python analyze.py from the original v1.1 dataset:
--   cleaned_orders, raw_order_audit, experiment_assignment, store_night_costs
-- Definitions: night = 00:00-03:59 IST; since launch = 2026-09-28 onward.
-- Important: store_night_costs contains EVERY enabled store x calendar night,
-- including zero-order nights. Q6 and Q7 subtract that complete fixed-cost ledger.

-- Q1. Clean, unique, non-test delivered orders (all 16 weeks).
SELECT COUNT(*) AS cleaned_delivered_orders
FROM cleaned_orders;

-- Q2. Net GMV (gross GMV minus linked refund GMV) by city since launch.
SELECT city_clean AS city,
       COUNT(*) AS delivered_orders,
       SUM(gmv) AS gross_gmv,
       SUM(refund_gmv) AS refunded_gmv,
       SUM(net_gmv) AS net_gmv
FROM cleaned_orders
WHERE since_launch = 1
GROUP BY city_clean
ORDER BY net_gmv DESC;

-- Q3. Share of since-launch delivered orders that are night orders.
SELECT 100.0 * SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) / COUNT(*) AS night_order_share_pct
FROM cleaned_orders
WHERE since_launch = 1;

-- Q4. Average order value (GMV), night versus day, since launch.
SELECT CASE WHEN is_night = 1 THEN 'Night' ELSE 'Day' END AS period,
       AVG(gmv) AS average_order_value
FROM cleaned_orders
WHERE since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC;

-- Q5. On-time delivery percentage, night versus day, since launch.
SELECT CASE WHEN is_night = 1 THEN 'Night' ELSE 'Day' END AS period,
       100.0 * AVG(CASE WHEN delivered_minutes <= promised_minutes THEN 1.0 ELSE 0.0 END) AS on_time_pct
FROM cleaned_orders
WHERE since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC;

-- Q6. Contribution margin per order, night versus day.
-- Supplied net revenue = 22% * (GMV - discount) + delivery fee.
-- Variable contribution is net revenue - rider cost - packaging.
-- Night fixed cost is the full store-night ledger, not only nights with orders.
WITH period_totals AS (
    SELECT is_night, COUNT(*) AS order_count, SUM(variable_cm) AS variable_contribution
    FROM cleaned_orders
    WHERE since_launch = 1
    GROUP BY is_night
), all_night_store_cost AS (
    SELECT SUM(fixed_cost) AS fixed_cost
    FROM store_night_costs
)
SELECT CASE WHEN p.is_night = 1 THEN 'Night' ELSE 'Day' END AS period,
       CASE WHEN p.is_night = 1
            THEN (p.variable_contribution - c.fixed_cost) / p.order_count
            ELSE p.variable_contribution / p.order_count
       END AS contribution_margin_per_order
FROM period_totals p CROSS JOIN all_night_store_cost c
ORDER BY p.is_night DESC;

-- Q7. City with the most negative night contribution margin per order.
WITH city_variable AS (
    SELECT city_clean, COUNT(*) AS night_orders, SUM(variable_cm) AS variable_contribution
    FROM cleaned_orders
    WHERE since_launch = 1 AND is_night = 1
    GROUP BY city_clean
), city_fixed AS (
    SELECT city_clean, SUM(fixed_cost) AS fixed_store_cost
    FROM store_night_costs
    GROUP BY city_clean
)
SELECT v.city_clean AS city,
       v.night_orders,
       v.variable_contribution,
       f.fixed_store_cost,
       v.variable_contribution - f.fixed_store_cost AS total_contribution,
       (v.variable_contribution - f.fixed_store_cost) / v.night_orders AS night_margin_per_order
FROM city_variable v JOIN city_fixed f ON f.city_clean = v.city_clean
ORDER BY night_margin_per_order ASC;

-- Q8. Night repeat rate among customers with at least one night order.
WITH customer_night_orders AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM cleaned_orders
    WHERE since_launch = 1 AND is_night = 1
    GROUP BY customer_id
)
SELECT 100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*) AS night_repeat_rate_pct,
       COUNT(*) AS customers_with_one_or_more_night_orders
FROM customer_night_orders;

-- Q9. Refunded GMV as a share of GMV, night versus day.
SELECT CASE WHEN is_night = 1 THEN 'Night' ELSE 'Day' END AS period,
       SUM(refund_gmv) AS refunded_gmv,
       SUM(gmv) AS gross_gmv,
       100.0 * SUM(refund_gmv) / SUM(gmv) AS refund_rate_pct
FROM cleaned_orders
WHERE since_launch = 1
GROUP BY is_night
ORDER BY is_night DESC;

-- Q10. Extra raw rows removed because their order_id had already appeared.
SELECT SUM(is_duplicate) AS duplicate_order_rows_removed
FROM raw_order_audit;

-- Q11. Number of raw order rows whose timestamp was explicitly stamped UTC (Z).
SELECT SUM(is_utc) AS raw_utc_rows
FROM raw_order_audit;

-- Q12. Night orders per assigned user and relative lift.
-- The LEFT JOIN retains assigned customers who placed zero night orders.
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
           MAX(CASE WHEN experiment_group = 'free_delivery' THEN night_orders_per_user END) OVER () /
           MAX(CASE WHEN experiment_group = 'control' THEN night_orders_per_user END) OVER () - 1
       ) AS lift_pct
FROM per_group
ORDER BY CASE experiment_group WHEN 'free_delivery' THEN 1 ELSE 2 END;

-- M1. Supporting analysis: order volume and unit economics by hour (since launch).
SELECT hour,
       CASE WHEN hour BETWEEN 0 AND 3 THEN 'Night' ELSE 'Day' END AS hour_band,
       COUNT(*) AS orders,
       AVG(gmv) AS average_order_value,
       AVG(net_revenue_as_spec) AS average_net_revenue,
       AVG(rider_cost) AS average_rider_cost,
       AVG(packaging_cost) AS average_packaging_cost,
       AVG(store_cost_alloc) AS average_allocated_night_store_cost,
       AVG(cm_after_store_as_spec) AS average_contribution_per_order,
       SUM(cm_after_store_as_spec) AS total_contribution
FROM cleaned_orders
WHERE since_launch = 1
GROUP BY hour
ORDER BY hour;

-- M2. Supporting analysis: contribution build-up by city and hour band/hour.
-- Store cost is allocated at store-night level; Q6/Q7 use the complete cost ledger.
SELECT city_clean AS city,
       CASE WHEN hour BETWEEN 0 AND 3 THEN 'Night' ELSE 'Day' END AS hour_band,
       hour,
       COUNT(*) AS orders,
       AVG(gmv) AS average_order_value,
       AVG(net_revenue_as_spec) AS average_net_revenue,
       AVG(rider_cost) AS average_rider_cost,
       AVG(packaging_cost) AS average_packaging_cost,
       AVG(store_cost_alloc) AS average_allocated_night_store_cost,
       AVG(cm_after_store_as_spec) AS contribution_per_order,
       SUM(cm_after_store_as_spec) AS total_contribution
FROM cleaned_orders
WHERE since_launch = 1
GROUP BY city_clean, hour
ORDER BY city_clean, hour;