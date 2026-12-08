-- Each "-- name:" block is one query. src/build.py runs them all and writes
-- every result to its own sheet in reports/sales_dashboard.xlsx.

-- name: yearly_kpis
SELECT year,
       ROUND(SUM(revenue))                               AS revenue,
       ROUND(SUM(profit))                                AS profit,
       ROUND(SUM(profit) / SUM(revenue), 4)              AS margin,
       COUNT(DISTINCT order_id)                          AS orders,
       ROUND(SUM(revenue) / COUNT(DISTINCT order_id))    AS avg_order_value
FROM v_sales
GROUP BY year
ORDER BY year;

-- name: monthly_revenue
SELECT month,
       revenue,
       ROUND(revenue / LAG(revenue) OVER (ORDER BY month) - 1, 4) AS growth_vs_prev_month
FROM (
    SELECT month, ROUND(SUM(revenue)) AS revenue
    FROM v_sales
    GROUP BY month
)
ORDER BY month;

-- name: region_vs_target
SELECT t.region,
       t.year,
       s.revenue,
       t.target_revenue,
       ROUND(s.revenue / t.target_revenue, 4) AS target_achieved
FROM targets t
JOIN (
    SELECT region, year, ROUND(SUM(revenue)) AS revenue
    FROM v_sales
    GROUP BY region, year
) s ON s.region = t.region AND s.year = t.year
ORDER BY t.year, s.revenue DESC;

-- name: category_performance
SELECT category,
       ROUND(SUM(revenue))                  AS revenue,
       ROUND(SUM(profit))                   AS profit,
       ROUND(SUM(profit) / SUM(revenue), 4) AS margin,
       ROUND(SUM(revenue) / (SELECT SUM(revenue) FROM v_sales), 4) AS revenue_share
FROM v_sales
GROUP BY category
ORDER BY revenue DESC;

-- name: above_average_products
-- Products that earn more than the average product.
SELECT product_name, category, ROUND(SUM(revenue)) AS revenue, SUM(quantity) AS units
FROM v_sales
GROUP BY product_name, category
HAVING SUM(revenue) > (
    SELECT AVG(product_revenue)
    FROM (SELECT SUM(revenue) AS product_revenue FROM v_sales GROUP BY product_name)
)
ORDER BY revenue DESC;

-- name: discount_impact
SELECT CASE
           WHEN discount = 0 THEN '1. None'
           WHEN discount <= 0.10 THEN '2. Up to 10%'
           ELSE '3. Over 10%'
       END                                  AS discount_band,
       COUNT(*)                             AS order_lines,
       ROUND(SUM(revenue))                  AS revenue,
       ROUND(SUM(profit) / SUM(revenue), 4) AS margin
FROM v_sales
GROUP BY discount_band
ORDER BY discount_band;

-- name: segment_channel
SELECT segment,
       channel,
       COUNT(DISTINCT customer_id) AS customers,
       COUNT(DISTINCT order_id)    AS orders,
       ROUND(SUM(revenue))         AS revenue
FROM v_sales
GROUP BY segment, channel
ORDER BY segment, revenue DESC;
