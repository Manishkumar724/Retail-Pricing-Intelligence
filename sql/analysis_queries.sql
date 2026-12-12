-- =============================================================================
-- Retail Pricing Intelligence System - Business Analysis SQL Queries
-- Answers the 12 core pricing, profitability, and competitor benchmark questions.
-- Note: Cost_Price, Competitor_*_Price, and Discount_Percentage are simulated.
-- =============================================================================

-- 1. Find the top 10 products by revenue
SELECT
    p.product_id,
    p.product_name,
    p.product_category,
    s.total_units_sold,
    pr.average_selling_price,
    s.total_revenue,
    s.profit,
    pr.profit_margin
FROM products p
JOIN product_sales s ON p.product_id = s.product_id
JOIN product_pricing pr ON p.product_id = pr.product_id
ORDER BY s.total_revenue DESC
LIMIT 10;

-- 2. Find the top 10 products by profit
SELECT
    p.product_id,
    p.product_name,
    p.product_category,
    s.total_units_sold,
    s.total_revenue,
    s.total_cost,
    s.profit,
    pr.profit_margin
FROM products p
JOIN product_sales s ON p.product_id = s.product_id
JOIN product_pricing pr ON p.product_id = pr.product_id
ORDER BY s.profit DESC
LIMIT 10;

-- 3. Identify the 10 products with the lowest profit margins
SELECT
    p.product_id,
    p.product_name,
    p.product_category,
    pr.average_selling_price,
    pr.cost_price,
    pr.profit_margin,
    s.total_revenue,
    s.profit
FROM products p
JOIN product_pricing pr ON p.product_id = pr.product_id
JOIN product_sales s ON p.product_id = s.product_id
ORDER BY pr.profit_margin ASC
LIMIT 10;

-- 4. Calculate average selling price by category
SELECT
    p.product_category,
    COUNT(*) AS product_count,
    ROUND(AVG(pr.average_selling_price), 2) AS avg_selling_price,
    ROUND(MIN(pr.average_selling_price), 2) AS min_selling_price,
    ROUND(MAX(pr.average_selling_price), 2) AS max_selling_price
FROM products p
JOIN product_pricing pr ON p.product_id = pr.product_id
GROUP BY p.product_category
ORDER BY avg_selling_price DESC;

-- 5. Calculate average profit margin by category
SELECT
    p.product_category,
    COUNT(*) AS product_count,
    ROUND(AVG(pr.profit_margin), 2) AS avg_profit_margin_pct,
    ROUND(AVG(pr.markup), 2) AS avg_markup_pct,
    ROUND(SUM(s.profit), 2) AS total_category_profit
FROM products p
JOIN product_pricing pr ON p.product_id = pr.product_id
JOIN product_sales s ON p.product_id = s.product_id
GROUP BY p.product_category
ORDER BY avg_profit_margin_pct DESC;

-- 6. Find products priced above the competitor average
SELECT
    p.product_id,
    p.product_name,
    p.product_category,
    pr.average_selling_price,
    c.competitor_avg_price,
    c.price_diff_vs_competitor,
    c.price_diff_pct_vs_competitor,
    c.competitiveness_status
FROM products p
JOIN product_pricing pr ON p.product_id = pr.product_id
JOIN competitor_pricing c ON p.product_id = c.product_id
WHERE c.competitiveness_status = 'Above Competitor Average'
ORDER BY c.price_diff_pct_vs_competitor DESC;

-- 7. Find products priced below the competitor average
SELECT
    p.product_id,
    p.product_name,
    p.product_category,
    pr.average_selling_price,
    c.competitor_avg_price,
    c.price_diff_vs_competitor,
    c.price_diff_pct_vs_competitor,
    c.competitiveness_status
FROM products p
JOIN product_pricing pr ON p.product_id = pr.product_id
JOIN competitor_pricing c ON p.product_id = c.product_id
WHERE c.competitiveness_status = 'Below Competitor Average'
ORDER BY c.price_diff_pct_vs_competitor ASC;

-- 8. Calculate total revenue by category
SELECT
    p.product_category,
    COUNT(*) AS product_count,
    SUM(s.total_units_sold) AS total_units_sold,
    ROUND(SUM(s.total_revenue), 2) AS total_revenue,
    ROUND(SUM(s.profit), 2) AS total_profit
FROM products p
JOIN product_sales s ON p.product_id = s.product_id
GROUP BY p.product_category
ORDER BY total_revenue DESC;

-- 9. Find the highest-selling products by quantity
SELECT
    p.product_id,
    p.product_name,
    p.product_category,
    s.total_units_sold,
    pr.average_selling_price,
    s.total_revenue,
    s.profit
FROM products p
JOIN product_sales s ON p.product_id = s.product_id
JOIN product_pricing pr ON p.product_id = pr.product_id
ORDER BY s.total_units_sold DESC
LIMIT 15;

-- 10. Calculate the percentage of products with profit margins below 15%
SELECT
    COUNT(*) AS total_products,
    SUM(CASE WHEN profit_margin < 15.0 THEN 1 ELSE 0 END) AS products_below_15_pct,
    ROUND(
        (SUM(CASE WHEN profit_margin < 15.0 THEN 1 ELSE 0 END) * 100.0) / COUNT(*),
        2
    ) AS pct_below_15_margin
FROM product_pricing;

-- 11. Compare current and discounted profitability
SELECT
    p.product_id,
    p.product_name,
    p.product_category,
    pr.average_selling_price AS current_price,
    pr.profit_margin AS current_margin_pct,
    pr.discount_percentage,
    pr.discounted_selling_price,
    pr.discounted_profit_margin AS discounted_margin_pct,
    ROUND(pr.profit_margin - pr.discounted_profit_margin, 2) AS margin_erosion_pts
FROM products p
JOIN product_pricing pr ON p.product_id = pr.product_id
WHERE pr.discount_percentage > 0
ORDER BY margin_erosion_pts DESC
LIMIT 20;

-- 12. Find products with unusually high differences between current prices and competitor prices
SELECT
    p.product_id,
    p.product_name,
    p.product_category,
    pr.average_selling_price,
    c.competitor_avg_price,
    c.price_diff_vs_competitor,
    c.price_diff_pct_vs_competitor,
    c.competitiveness_status
FROM products p
JOIN product_pricing pr ON p.product_id = pr.product_id
JOIN competitor_pricing c ON p.product_id = c.product_id
WHERE ABS(c.price_diff_pct_vs_competitor) >= 15.0
ORDER BY ABS(c.price_diff_pct_vs_competitor) DESC
LIMIT 25;
