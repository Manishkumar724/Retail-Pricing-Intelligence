-- =============================================================================
-- Retail Pricing Intelligence System - SQLite Database Schema
-- Normalized relational structure for Products, Pricing, Sales, and Competitors
-- =============================================================================

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS competitor_pricing;
DROP TABLE IF EXISTS product_sales;
DROP TABLE IF EXISTS product_pricing;
DROP TABLE IF EXISTS products;

-- 1. Products Dimension Table
CREATE TABLE products (
    product_id          TEXT PRIMARY KEY,
    product_name        TEXT NOT NULL,
    product_category    TEXT NOT NULL
);

-- 2. Product Pricing & Simulated Cost / Margin Table
CREATE TABLE product_pricing (
    product_id                  TEXT PRIMARY KEY,
    average_selling_price       REAL NOT NULL,
    minimum_selling_price       REAL NOT NULL,
    maximum_selling_price       REAL NOT NULL,
    cost_price                  REAL NOT NULL, -- Simulated
    discount_percentage         REAL NOT NULL, -- Simulated
    profit_per_unit             REAL NOT NULL,
    profit_margin               REAL NOT NULL,
    markup                      REAL NOT NULL,
    discounted_selling_price    REAL NOT NULL,
    discounted_profit_per_unit  REAL NOT NULL,
    discounted_profit_margin    REAL NOT NULL,
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

-- 3. Product Sales Performance Table
CREATE TABLE product_sales (
    product_id          TEXT PRIMARY KEY,
    total_units_sold    INTEGER NOT NULL,
    total_revenue       REAL NOT NULL,
    total_cost          REAL NOT NULL,
    profit              REAL NOT NULL,
    number_of_invoices  INTEGER NOT NULL,
    first_sale_date     TEXT NOT NULL,
    last_sale_date      TEXT NOT NULL,
    number_of_countries INTEGER NOT NULL,
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

-- 4. Competitor Pricing Table (Simulated Benchmarks)
CREATE TABLE competitor_pricing (
    product_id                      TEXT PRIMARY KEY,
    competitor_a_price              REAL NOT NULL, -- Simulated
    competitor_b_price              REAL NOT NULL, -- Simulated
    competitor_c_price              REAL NOT NULL, -- Simulated
    competitor_avg_price            REAL NOT NULL, -- Simulated avg
    price_diff_vs_competitor        REAL NOT NULL,
    price_diff_pct_vs_competitor    REAL NOT NULL,
    competitiveness_status          TEXT NOT NULL,
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

CREATE INDEX idx_products_category ON products(product_category);
CREATE INDEX idx_pricing_margin ON product_pricing(profit_margin);
CREATE INDEX idx_competitor_status ON competitor_pricing(competitiveness_status);
