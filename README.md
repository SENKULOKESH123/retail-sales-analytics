# Retail Sales Performance Analysis

End-to-end analysis of a 4-year retail sales dataset (8,399 order lines, 795 customers, 2009–2012), built to answer two questions a business actually asks:

- **Where is revenue coming from, and how profitable is it?**
- **Are we buying revenue with discount, and at what cost?**

Everything here is reproducible: `clean_data.py` → `build_excel.py` → `build_dashboard.py`.

---

## Headline numbers

| Metric | Value |
|---|---|
| Total revenue | $14,915,601 |
| Total profit | $1,521,768 |
| Overall margin | 10.2% |
| Orders | 5,496 |
| Average order value | $2,714 |
| Loss-making order lines | 4,264 of 8,399 (50.8%) |
| Revenue from top 20% of customers | 46.5% |

---

## The four findings that matter

### 1. Furniture is a third of revenue and almost none of the profit
| Category | Revenue | Share | Margin |
|---|---|---|---|
| Technology | $5,984,248 | 40.1% | 14.8% |
| Furniture | $5,178,591 | 34.7% | **2.3%** |
| Office Supplies | $3,752,762 | 25.2% | 13.8% |

Furniture generates $5.2M in sales and returns $117K in profit. Technology generates slightly more revenue and returns **$886K — 7.5× as much**. Within Furniture, the drag is concentrated: **Tables (−$99,063 profit)** and **Bookcases (−$33,582)** are both net loss-makers before any other category is considered.

### 2. Margin falls as discount deepens — and 6–10% is already too much
| Discount band | Order lines | Margin | Loss-making lines |
|---|---|---|---|
| 0% | 756 | 12.6% | 46.3% |
| 1–5% | 3,906 | 12.0% | 48.3% |
| 6–10% | 3,732 | **7.8%** | 54.2% |

Going from no discount to 6–10% gives up **4.8 margin points** and pushes more than half of all lines into a loss. At the per-rate level the effect is sharper: 3% discount holds 16.7% margin, while 10% discount delivers 6.5%.

*Caveat:* bands above 10% contain only 1–2 rows each and are excluded from conclusions. The workbook and dashboard both flag this rather than quoting a dramatic number off a sample of two.

### 3. Delivery Truck costs 6× Regular Air for identical delivery time
| Ship mode | Shipments | Avg delivery | Avg cost |
|---|---|---|---|
| Express Air | 983 | 2.00 days | $7.99 |
| Regular Air | 6,270 | 2.04 days | $7.66 |
| Delivery Truck | 1,146 | 2.04 days | **$45.35** |

Delivery Truck absorbs **$51,972** — 48% of total shipping spend — across 1,146 shipments, with no measurable speed advantage over Regular Air. This is the clearest cost-recovery opportunity in the dataset.

### 4. Revenue is concentrated but not dangerously so
The top 20% of customers (159 of 795) account for 46.5% of revenue. That is a normal Pareto shape — worth monitoring, not yet a red flag.

---

## Repository layout

```
├── data/
│   ├── raw/superstore_sales_raw.csv        # untouched source extract
│   └── processed/                          # cleaned data + rollups + kpi.json
├── clean_data.py                           # cleaning pipeline (documented, idempotent)
├── sql/analysis_queries.sql                # 10 analytical queries (SQLite/MySQL 8+)
├── run_queries.py                          # loads the CSV into SQLite and runs all queries
├── build_excel.py                          # builds the Excel workbook
├── excel/Retail_Sales_Dashboard.xlsx       # 8-sheet workbook, live formulas + charts
├── build_dashboard.py                      # builds the HTML dashboard
├── dashboard/index.html                    # self-contained interactive dashboard
└── powerbi/
    ├── POWERBI_BUILD_GUIDE.md              # step-by-step model + DAX build
    ├── fact_sales.csv                      # star-schema fact table
    └── dim_*.csv                           # dimension tables
```

---

## Data cleaning (what was actually wrong with the file)

The raw extract had real problems, logged in `data/processed/kpi.json`:

| Issue | Count | Handling |
|---|---|---|
| CR-only line endings | entire file | normalised to LF before parsing |
| Exact duplicate rows | 0 | removed (none found) |
| Duplicate Row IDs | 0 | de-duplicated by `Row ID` |
| Missing `Product Base Margin` | 63 | imputed with **sub-category median** |
| Invalid dates | 0 | parsed to ISO; range asserted |
| Non-positive quantities | 0 | dropped |
| Sales/Profit decimal noise | pervasive | rounded to 2dp |

Derived fields added: `Order Year`, `Order Month`, `Ship Days` (Ship Date − Order Date), `Margin %`, `Is Loss`, `Discount Band`, `Revenue Band`.

**Method note:** the median imputation is deliberate over a global mean — margin is a sub-category property, so the sub-category median preserves the within-group distribution instead of pulling it toward the overall average.

---

## SQL layer

`sql/analysis_queries.sql` holds 10 queries, all executed and verified against SQLite via `run_queries.py`:

1. Headline KPIs · 2. Monthly MoM growth (`LAG`) · 3. Category ranking (`RANK`) · 4. Discount impact (CASE banding) · 5. Loss-making sub-categories · 6. Region × segment matrix · 7. Discount threshold analysis · 8. Shipping efficiency · 9. Top customers · 10. Customer Pareto (`NTILE`)

```bash
python3 run_queries.py
```

---

## Excel workbook

`excel/Retail_Sales_Dashboard.xlsx` — 8 sheets: Dashboard, Monthly, By Category, By Region, Discount, Shipping, Notes, Data.

Every dashboard figure is a **live formula** against the `Data` sheet (`SUM`, `SUMIFS`, `SUMPRODUCT` distinct-count, `RANK`, `IFERROR`, window-style running totals) — no hardcoded numbers. Add rows to `Data` and the dashboard recalculates. Includes 5 native charts, a conditional-formatted margin column, and a documented methodology sheet.

---

## Interactive dashboard

Open `dashboard/index.html` in any browser — no server, no internet, no dependencies. Charts are drawn as inline SVG by vanilla JavaScript: category filter, metric toggle, hover tooltips on every data point, and a region × segment heatmap.

---

## Star-schema data model

The data is modelled into a star schema — one fact table at order-line grain plus five dimensions:

| Table | Rows | Grain |
|---|---|---|
| `fact_sales` | 8,399 | one row per order line |
| `dim_date` | 1,460 | one row per calendar day (marked date table) |
| `dim_customer` | 795 | one row per customer |
| `dim_product` | 1,263 | one row per product |
| `dim_region` | 13 | region × province |
| `dim_shipmode` | 15 | ship mode × order priority |

Surrogate integer keys, single-direction one-to-many relationships, all foreign keys resolved and asserted in `build_powerbi_model.py`.

`powerbi/POWERBI_BUILD_GUIDE.md` documents how to load this model into Power BI, including the Power Query typing steps and 8 DAX measures (Total Sales, Total Profit, Margin %, MoM Growth %, YoY Growth %, AOV, Loss Line %, Discount Impact). **The `.pbix` itself is not included** — the guide is the build recipe, and the CSVs above are the actual artifact.

---

## Reproduce it

```bash
pip install pandas openpyxl
python3 clean_data.py       # clean + rollups + kpi.json
python3 run_queries.py      # verify all 10 SQL queries
python3 build_excel.py      # Excel workbook
python3 build_dashboard.py  # HTML dashboard
```

---

## What I'd do next with real time

- Statistical significance testing on the discount/margin relationship (chi-square on loss-line share) rather than band comparison alone
- Cohort retention by first-purchase month — the dataset supports it
- Elasticity model per sub-category to set an optimal discount ceiling instead of a blanket rule

---

*Dataset: public Superstore sales extract. Analysis, cleaning decisions, and interpretations are original.*
