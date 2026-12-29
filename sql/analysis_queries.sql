-- =====================================================================
-- analysis_queries.sql
-- Retail Sales Performance Analysis — Superstore dataset (2009-2012)
-- Dialect: SQLite (tested) / MySQL 8+ (see notes at the bottom)
-- Table: sales  (loaded from data/processed/superstore_clean.csv)
-- =====================================================================


-- ---------------------------------------------------------------------
-- Q1. Headline KPIs: revenue, profit, margin, order count, AOV
-- Business question: how big is the business and how profitable is it?
-- ---------------------------------------------------------------------
SELECT
    ROUND(SUM(Sales), 2)                            AS total_revenue,
    ROUND(SUM(Profit), 2)                           AS total_profit,
    ROUND(SUM(Profit) * 100.0 / SUM(Sales), 2)      AS overall_margin_pct,
    COUNT(DISTINCT OrderID)                         AS total_orders,
    COUNT(*)                                        AS order_lines,
    ROUND(SUM(Sales) / COUNT(DISTINCT OrderID), 2)  AS avg_order_value,
    ROUND(AVG(Discount) * 100, 2)                   AS avg_discount_pct
FROM sales;


-- ---------------------------------------------------------------------
-- Q2. Monthly revenue with month-over-month growth
-- Business question: is revenue growing, and where are the turns?
-- Uses a window function (LAG) over the monthly rollup.
-- ---------------------------------------------------------------------
WITH monthly AS (
    SELECT
        OrderMonth,
        ROUND(SUM(Sales), 2)  AS revenue,
        ROUND(SUM(Profit), 2) AS profit
    FROM sales
    GROUP BY OrderMonth
)
SELECT
    OrderMonth,
    revenue,
    profit,
    LAG(revenue) OVER (ORDER BY OrderMonth)                       AS prev_month_revenue,
    ROUND(revenue - LAG(revenue) OVER (ORDER BY OrderMonth), 2)   AS revenue_change,
    ROUND(
        (revenue - LAG(revenue) OVER (ORDER BY OrderMonth)) * 100.0
        / LAG(revenue) OVER (ORDER BY OrderMonth), 2
    )                                                             AS mom_growth_pct
FROM monthly
ORDER BY OrderMonth;


-- ---------------------------------------------------------------------
-- Q3. Category performance ranked by revenue, with share of total
-- Business question: which category carries the business?
-- ---------------------------------------------------------------------
SELECT
    ProductCategory,
    ROUND(SUM(Sales), 2)                                      AS revenue,
    ROUND(SUM(Profit), 2)                                     AS profit,
    ROUND(SUM(Profit) * 100.0 / SUM(Sales), 2)                AS margin_pct,
    ROUND(SUM(Sales) * 100.0 / (SELECT SUM(Sales) FROM sales), 2) AS revenue_share_pct,
    COUNT(DISTINCT OrderID)                                   AS orders,
    RANK() OVER (ORDER BY SUM(Sales) DESC)                    AS revenue_rank
FROM sales
GROUP BY ProductCategory
ORDER BY revenue DESC;


-- ---------------------------------------------------------------------
-- Q4. The core finding: how discount depth erodes margin
-- Business question: are we buying revenue with discount, and at what cost?
-- ---------------------------------------------------------------------
SELECT
    CASE
        WHEN Discount = 0              THEN '0%'
        WHEN Discount <= 0.05          THEN '1-5%'
        WHEN Discount <= 0.10          THEN '6-10%'
        WHEN Discount <= 0.15          THEN '11-15%'
        WHEN Discount <= 0.20          THEN '16-20%'
        ELSE '20%+'
    END                                                       AS discount_band,
    COUNT(*)                                                  AS order_lines,
    ROUND(SUM(Sales), 2)                                      AS revenue,
    ROUND(SUM(Profit), 2)                                     AS profit,
    ROUND(SUM(Profit) * 100.0 / SUM(Sales), 2)                AS margin_pct,
    ROUND(SUM(CASE WHEN Profit < 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS loss_line_share_pct
FROM sales
GROUP BY discount_band
ORDER BY MIN(Discount);


-- ---------------------------------------------------------------------
-- Q5. Sub-categories destroying the most profit
-- Business question: what should we fix or drop first?
-- ---------------------------------------------------------------------
SELECT
    ProductSubCategory,
    ROUND(SUM(Sales), 2)                        AS revenue,
    ROUND(SUM(Profit), 2)                       AS profit,
    ROUND(SUM(Profit) * 100.0 / SUM(Sales), 2)  AS margin_pct,
    COUNT(*)                                    AS order_lines
FROM sales
GROUP BY ProductSubCategory
HAVING SUM(Profit) < 0
ORDER BY profit ASC
LIMIT 10;


-- ---------------------------------------------------------------------
-- Q6. Region x segment matrix — where the profitable pockets are
-- Business question: which combinations actually make money?
-- ---------------------------------------------------------------------
SELECT
    Region,
    CustomerSegment,
    ROUND(SUM(Sales), 2)                        AS revenue,
    ROUND(SUM(Profit), 2)                       AS profit,
    ROUND(SUM(Profit) * 100.0 / SUM(Sales), 2)  AS margin_pct,
    COUNT(DISTINCT OrderID)                     AS orders
FROM sales
GROUP BY Region, CustomerSegment
HAVING SUM(Sales) > 100000
ORDER BY profit DESC;


-- ---------------------------------------------------------------------
-- Q7. Discount threshold: at what discount level do lines start losing money?
-- Business question: what is the maximum safe discount?
-- ---------------------------------------------------------------------
SELECT
    ROUND(Discount, 2)                                        AS discount_rate,
    COUNT(*)                                                  AS order_lines,
    ROUND(SUM(Profit) * 100.0 / SUM(Sales), 2)                AS margin_pct,
    ROUND(SUM(CASE WHEN Profit < 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS loss_line_share_pct
FROM sales
WHERE Discount > 0
GROUP BY ROUND(Discount, 2)
HAVING COUNT(*) >= 50
ORDER BY discount_rate;


-- ---------------------------------------------------------------------
-- Q8. Shipping performance by ship mode
-- Business question: are we paying for speed we don't deliver?
-- ---------------------------------------------------------------------
SELECT
    ShipMode,
    COUNT(*)                                AS shipments,
    ROUND(AVG(ShipDays), 2)                 AS avg_ship_days,
    ROUND(AVG(ShippingCost), 2)             AS avg_shipping_cost,
    ROUND(SUM(ShippingCost), 2)             AS total_shipping_cost,
    ROUND(AVG(OrderQuantity), 2)            AS avg_units_per_line
FROM sales
GROUP BY ShipMode
ORDER BY avg_ship_days;


-- ---------------------------------------------------------------------
-- Q9. Top 10 customers by profit contribution
-- Business question: who are the customers worth protecting?
-- ---------------------------------------------------------------------
SELECT
    CustomerName,
    COUNT(DISTINCT OrderID)                     AS orders,
    ROUND(SUM(Sales), 2)                        AS revenue,
    ROUND(SUM(Profit), 2)                       AS profit,
    ROUND(SUM(Profit) * 100.0 / SUM(Sales), 2)  AS margin_pct
FROM sales
GROUP BY CustomerName
ORDER BY profit DESC
LIMIT 10;


-- ---------------------------------------------------------------------
-- Q10. Pareto check: what share of revenue comes from the top 20% of customers?
-- Business question: is revenue dangerously concentrated?
-- ---------------------------------------------------------------------
WITH cust AS (
    SELECT CustomerName, SUM(Sales) AS revenue
    FROM sales
    GROUP BY CustomerName
),
ranked AS (
    SELECT
        CustomerName,
        revenue,
        NTILE(5) OVER (ORDER BY revenue DESC) AS quintile
    FROM cust
)
SELECT
    quintile,
    COUNT(*)                                                     AS customers,
    ROUND(SUM(revenue), 2)                                       AS revenue,
    ROUND(SUM(revenue) * 100.0 / (SELECT SUM(Sales) FROM sales), 2) AS revenue_share_pct
FROM ranked
GROUP BY quintile
ORDER BY quintile;


-- =====================================================================
-- MySQL 8+ notes
--   * The syntax above runs unchanged on MySQL 8 (CTEs and window
--     functions are supported from MySQL 8.0).
--   * For MySQL < 8.0, replace LAG()/RANK()/NTILE() with self-joins on
--     the aggregated subquery.
--   * Column names are unquoted and use no reserved words, so no
--     backtick escaping is required.
-- =====================================================================
