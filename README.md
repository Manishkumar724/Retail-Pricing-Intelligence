# Retail Pricing Intelligence – Data-Driven Product Pricing & Profitability Analysis

**Live Application:** [https://retail-pricing-intelligence.streamlit.app/](https://retail-pricing-intelligence.streamlit.app/)

## 1. Project Overview
**Retail Pricing Intelligence** is an end-to-end Business Analytics and Data Engineering web application built with **Python, Pandas, SQLite, Plotly, and Streamlit**. It enables retail pricing teams to evaluate historical product revenue, audit SKU-level profitability, benchmark prices against competitors, test promotional discount impacts, and calculate transparent rule-based selling prices.

> **Analytical Disclosure:** Historical transaction records (invoices, quantities, unit prices, dates, countries) come from the UCI Online Retail dataset. **Product costs (`Cost_Price`), competitor prices (`Competitor_A/B/C_Price`), and promotional discounts (`Discount_Percentage`) are deterministically simulated** for analytical demonstration and do not represent verified live market prices or actual supplier costs.

---

## 2. Business Problem
Online retailers frequently struggle to balance competitive market pricing with sustainable gross margins. Without SKU-level cost visibility, revenue-weighted pricing metrics, and structured discount guardrails, high-revenue products can silently erode profitability when promotional discounts are applied.

---

## 3. Project Objectives
1. Clean and validate historical retail transaction data while documenting non-merchandise exclusions.
2. Aggregate transactions into a product-level pricing master using **revenue-weighted average selling prices**.
3. Simulate reproducible, category-aware product costs, competitor benchmarks, and discount scenarios.
4. Distinguish **Profit Margin** from **Markup** and model post-discount margin erosion.
5. Build a normalized **SQLite** database and 12 SQL analytical queries.
6. Deliver a **rule-based Price Estimator** (no machine learning) with Conservative, Balanced, and Premium scenarios.
7. Provide an interactive 5-page **Streamlit** BI application with CSV and multi-sheet Excel exports.

---

## 4. Dataset Description
- **Working File Used:** `data/raw/Retail_Pricing_Working_Dataset.xlsx` (a deterministic 75,000-row monthly stratified sample of the cleaned UCI Online Retail dataset; original source contains 541,909 rows).
- **Date Range:** December 2010 – December 2011.
- **Currency:** British Pounds (**GBP, £**).
- **Columns:** `InvoiceNo`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`, `UnitPrice`, `CustomerID`, `Country`.

---

## 5. Dataset Source & Attribution
- **Source:** UCI Machine Learning Repository – *Online Retail Dataset* (Chen, Sain, & Guo, 2012).
- **Licence:** Creative Commons Attribution 4.0 International (**CC BY 4.0**).
- **Usage Note:** Raw `.xlsx` files are excluded from Git via `.gitignore`. Place `Online Retail.xlsx` or `Retail_Pricing_Working_Dataset.xlsx` in `data/raw/` before running locally or deploying.

---

## 6. Data Cleaning Process
Implemented in `src/data_cleaning.py` and `notebooks/02_data_cleaning.py`:
- Remove cancelled invoices (`InvoiceNo` starting with `C`).
- Remove non-positive `Quantity <= 0` and `UnitPrice <= 0`.
- Remove missing/blank `Description` and `StockCode`, invalid `InvoiceDate`, and exact duplicate rows.
- Preserve missing `CustomerID` values (18,750 rows in the cleaned merchandise sample) because customer IDs are not required for product-level pricing.
- Trim whitespace from `Description`.
- **Non-Merchandise Flagging:** 313 non-merchandise records (`POST`, `DOT`, `M`, `C2`, `BANK CHARGES`, `AMAZONFEE`) are explicitly flagged and excluded from the merchandise pricing master, leaving **74,687 validated merchandise transactions** across **3,469 distinct products** and **38 countries**.

---

## 7. Feature Engineering
Implemented in `src/feature_engineering.py` and `notebooks/03_product_analysis.py`:
- **Revenue-Weighted Average Selling Price:** `Total_Revenue / Total_Units_Sold` (avoids unweighted transaction-mean distortion).
- **Canonical Product Name:** Most frequent valid `Description` per `StockCode` (alphabetical tie-breaker).
- **Transparent Keyword Categorization:** Maps products into 9 categories (*Home & Kitchen, Decorative Items, Fashion & Lifestyle, Stationery, Lighting, Seasonal Products, Toys & Games, Gifts & Accessories, Other / Uncategorized*).
- **Reproducible Simulation (`RANDOM_SEED = 42`):** Per-product deterministic hashing ensures `Cost_Price`, `Competitor_A/B/C_Price`, and `Discount_Percentage` remain identical across sessions.
- **Profitability Metrics:** `Revenue`, `Total_Cost`, `Profit`, `Profit_Margin (%)`, `Markup (%)`, `Discounted_Selling_Price`, `Discounted_Profit_Per_Unit`, `Discounted_Profit_Margin (%)`, and `Competitiveness_Status` (±5% tolerance).

---

## 8. Pricing Methodology
The **Retail Price Estimator** (`src/pricing_engine.py`) uses transparent rule-based gross-margin formulas (not machine learning):

- **Required Net Selling Price:** `Cost Price / (1 - Target Margin / 100)`
- **Required List Price (with discount):** `Cost Price / ((1 - Target Margin / 100) × (1 - Discount / 100))`

*Example:* Cost = £20.00, Target Margin = 30%, Expected Discount = 10% → Net Price = **£28.57**, List Price = **£31.75**, Profit/Unit = **£8.57**, Net Margin = **30.0%**.

---

## 9. Business Questions Answered
1. Top revenue-generating products
2. Top profit-generating products
3. Lowest profit-margin SKUs
4. Price comparison vs. simulated competitors
5. Category-level profitability & margin ranking
6. Overpriced vs. underpriced SKUs
7. Rule-based target selling price calculation
8. Discount impact on unit profit & margin
9. SKUs requiring pricing or cost review
10. Metric-backed strategic recommendations

---

## 10. Technology Stack
- **Language:** Python 3.13
- **Data Processing:** Pandas, NumPy, OpenPyXL
- **Database & SQL:** SQLite3 (`retail_pricing.db`, `sql/schema.sql`, `sql/analysis_queries.sql`)
- **Visualization & UI:** Streamlit, Plotly, Custom CSS
- **Testing:** Pytest

---

## 11. Application Features
- **Home & Export Hub (`app/app.py`):** Executive KPIs, data quality report, CSV & multi-sheet Excel export.
- **01 · Pricing Overview:** 6 KPIs, global filters (category, search, price, margin, country), 6 interactive Plotly charts, sortable table.
- **02 · Competitor Analysis:** 3-competitor scatter benchmarks, price distribution boxplot, category comparison, color-coded status table.
- **03 · Profitability Analysis:** Category profit/margin charts, cost vs. price scatter, discount erosion comparison, conditional-formatted table.
- **04 · Price Estimator:** Interactive calculator with validation, Conservative/Balanced/Premium scenario cards, formula walkthrough, trade-off analysis.
- **05 · Business Insights:** Dynamic metric-backed insights with priority filtering and CSV download.

---

## 12. Database Structure
`retail_pricing.db` (defined in `sql/schema.sql`) contains 4 relational tables keyed on `product_id`:
- `products` (`product_id`, `product_name`, `product_category`)
- `product_pricing` (`average_selling_price`, `cost_price`, `profit_margin`, `markup`, `discounted_*`)
- `product_sales` (`total_units_sold`, `total_revenue`, `total_cost`, `profit`, `number_of_invoices`, `first_sale_date`, `last_sale_date`, `number_of_countries`)
- `competitor_pricing` (`competitor_a/b/c_price`, `competitor_avg_price`, `price_diff_*`, `competitiveness_status`)

---

## 13. Installation Instructions
```bash
git clone https://github.com/Manishkumar724/Retail-Pricing-Intelligence.git
cd Retail-Pricing-Intelligence
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
```
Place `Online Retail.xlsx` or `Retail_Pricing_Working_Dataset.xlsx` inside `data/raw/`.

---

## 14. How to Run the Project
```bash
# 1. Run data pipeline scripts
python notebooks/01_data_exploration.py
python notebooks/02_data_cleaning.py
python notebooks/03_product_analysis.py
python src/database.py

# 2. Run automated tests
pytest tests -v

# 3. Launch Streamlit application
streamlit run app/app.py
```

---

## 15. Deployment (Streamlit Community Cloud)
1. Push the repository (excluding `data/raw/*.xlsx` and `retail_pricing.db`) to GitHub.
2. In Streamlit Community Cloud, select the repository and set the main file path to `app/app.py`.
3. Ensure `data/processed/cleaned_transactions.csv`, `data/processed/retail_pricing_master.csv`, and `data/processed/data_quality_report.csv` are committed (or place the raw Excel file in `data/raw/`). The app automatically initializes `retail_pricing.db` on first load.

---

## 16. Screenshots Section
*Add screenshots of the 5 Streamlit pages here after deploying or running locally.*

---

## 17. Limitations
- Product costs, competitor prices, and discounts are **simulated** and do not reflect live supplier quotes or market scraping.
- The rule-based pricing engine does not model demand elasticity, inventory constraints, or seasonal price sensitivity.
- Analysis uses a 75,000-row monthly stratified sample of the full 541,909-row UCI dataset.

---

## 18. Future Improvements
- Integrate live competitor price feeds or supplier ERP cost tables.
- Add price elasticity estimation using historical quantity-price variations.
- Incorporate customer RFM segmentation for targeted promotional pricing.

---

## 19. Author Information
**Manish Kumar**  
Portfolio: [https://manishkumar724.github.io/Portfolio/](https://manishkumar724.github.io/Portfolio/)  
GitHub: [https://github.com/Manishkumar724](https://github.com/Manishkumar724)
