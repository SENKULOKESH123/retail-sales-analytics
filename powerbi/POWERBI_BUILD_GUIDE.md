# Power BI Build Guide — Retail Sales Performance

A `.pbix` cannot be generated outside Power BI Desktop, so this guide plus the ready-made star-schema CSVs in this folder gets you to a finished report in **about 40 minutes**. Follow the steps in order.

> **Before you start:** you need Power BI Desktop (free, Windows). Download from Microsoft Store or powerbi.microsoft.com. Mac users: Power BI Desktop is Windows-only — run it in a Windows VM, or skip to the `dashboard/index.html` version.

---

## Step 1 — Load the data (5 min)

1. Open Power BI Desktop → **Get data** → **Text/CSV**.
2. Import all six files from this folder, one at a time:
   - `fact_sales.csv`
   - `dim_date.csv`
   - `dim_customer.csv`
   - `dim_product.csv`
   - `dim_region.csv`
   - `dim_shipmode.csv`
3. For each one, click **Transform Data** (not Load) so you land in Power Query.

---

## Step 2 — Clean in Power Query (8 min)

For each table:

- **Header row**: *Home → Use First Row as Headers* (should already be correct).
- **Data types** — set these explicitly, do not let Power BI guess:

| Table | Column | Type |
|---|---|---|
| fact_sales | OrderDateKey, ShipDateKey | Whole Number |
| fact_sales | CustomerKey, ProductKey, RegionKey, ShipModeKey | Whole Number |
| fact_sales | Quantity, ShipDays, IsLoss | Whole Number |
| fact_sales | Discount | Decimal Number |
| fact_sales | Sales, Profit, ShippingCost, UnitPrice | Decimal Number |
| dim_date | DateKey | Whole Number |
| dim_date | Date | Date |
| dim_* | *Key columns | Whole Number |

Then click **Close & Apply**.

---

## Step 3 — Build the star schema (5 min)

Go to **Model view**. Drag to create these relationships (all **one-to-many**, single direction, fact on the *many* side):

| From (one) | To (many) |
|---|---|
| `dim_date[DateKey]` | `fact_sales[OrderDateKey]` |
| `dim_customer[CustomerKey]` | `fact_sales[CustomerKey]` |
| `dim_product[ProductKey]` | `fact_sales[ProductKey]` |
| `dim_region[RegionKey]` | `fact_sales[RegionKey]` |
| `dim_shipmode[ShipModeKey]` | `fact_sales[ShipModeKey]` |

Mark `dim_date` as a **date table**: select the table → *Table tools → Mark as date table → Date*.

**Important:** do **not** relate `dim_date[DateKey]` to `fact_sales[ShipDateKey]` as an active relationship. If you want ship-date analysis, add it as an **inactive** relationship and activate it with `USERELATIONSHIP()` in a measure.

---

## Step 4 — DAX measures (10 min)

Create a new measure table (*Home → Enter data*, name it `_Measures`), then add each measure:

```dax
Total Sales = SUM ( fact_sales[Sales] )

Total Profit = SUM ( fact_sales[Profit] )

Total Orders = DISTINCTCOUNT ( fact_sales[OrderID] )

Total Units = SUM ( fact_sales[Quantity] )

Margin % = DIVIDE ( [Total Profit], [Total Sales] )

Avg Order Value = DIVIDE ( [Total Sales], [Total Orders] )

Avg Discount % = AVERAGE ( fact_sales[Discount] )

Loss Line % =
DIVIDE (
    CALCULATE ( COUNTROWS ( fact_sales ), fact_sales[IsLoss] = 1 ),
    COUNTROWS ( fact_sales )
)
```

**Time intelligence** (works because `dim_date` is marked as a date table):

```dax
Sales PM = CALCULATE ( [Total Sales], DATEADD ( dim_date[Date], -1, MONTH ) )

MoM Growth % =
VAR Prev = [Sales PM]
RETURN DIVIDE ( [Total Sales] - Prev, Prev )

Sales PY = CALCULATE ( [Total Sales], SAMEPERIODLASTYEAR ( dim_date[Date] ) )

YoY Growth % =
VAR Prev = [Sales PY]
RETURN DIVIDE ( [Total Sales] - Prev, Prev )

Sales Running Total =
CALCULATE (
    [Total Sales],
    FILTER ( ALLSELECTED ( dim_date[Date] ), dim_date[Date] <= MAX ( dim_date[Date] ) )
)
```

**The discount analysis** — this reproduces the core finding:

```dax
Discount Band =
SWITCH (
    TRUE (),
    fact_sales[Discount] = 0,    "0%",
    fact_sales[Discount] <= 0.05, "1-5%",
    fact_sales[Discount] <= 0.10, "6-10%",
    fact_sales[Discount] <= 0.15, "11-15%",
    fact_sales[Discount] <= 0.20, "16-20%",
    "20%+"
)
```

Make that a **calculated column** (not a measure), then add:

```dax
Lines in Band = COUNTROWS ( fact_sales )

Profit at This Band =
CALCULATE ( [Total Profit], ALLEXCEPT ( fact_sales, fact_sales[Discount Band] ) )

Margin at Band % =
CALCULATE ( [Margin %], ALLEXCEPT ( fact_sales, fact_sales[Discount Band] ) )
```

---

## Step 5 — Build the report page (10 min)

**Top row — KPI cards:** `Total Sales`, `Total Profit`, `Margin %`, `Avg Order Value`, `Loss Line %`. Format each card: callout value 28pt, label 10pt, no background, thin bottom border.

**Chart 1 — Line chart:** `dim_date[MonthYear]` on X, `Total Sales` on Y. Add a slicer on `dim_product[Category]`.

**Chart 2 — Clustered bar:** `dim_product[Category]` on Y, `Total Sales` and `Total Profit` on X.

**Chart 3 — Column chart:** `Discount Band` on X, `Margin at Band %` on Y. Add `Lines in Band` to the tooltip. **Crucial:** add a visual-level filter `Lines in Band >= 100` so the 1–2 row bands don't distort the chart — the same decision documented in the Excel workbook.

**Chart 4 — Matrix:** Rows `dim_region[Region]`, Columns `dim_customer[CustomerSegment]`, Values `Total Sales` with a background colour scale. This is your region × segment heatmap.

**Chart 5 — Bar chart:** `dim_shipmode[ShipMode]` on Y, average shipping cost on X. Create:

```dax
Avg Shipping Cost = AVERAGE ( fact_sales[ShippingCost] )
```

**Slicers:** `dim_date[Year]`, `dim_product[Category]`, `dim_customer[CustomerSegment]`.

**One text box** at the top with the two headline findings in a sentence each. A report without a stated takeaway is a chart dump.

---

## Step 6 — Publish and screenshot (5 min)

1. **File → Save as** → `Retail_Sales_Performance.pbix`, save it into this `powerbi/` folder.
2. If you have a Power BI account: **Home → Publish** to *My Workspace*, then **File → Embed report → Website or portal** and copy the link into your README.
3. Regardless: take a **full-page screenshot** of the finished report and save it as `powerbi/report_screenshot.png`. This is what recruiters and GitHub visitors will actually see.
4. Commit both `Retail_Sales_Performance.pbix` and the screenshot.

> `.pbix` files are binary and can be 20–100 MB. If yours is large, add `*.pbix` to `.gitignore` and commit only the screenshot + the DAX in this guide — that is a defensible, common practice as long as the screenshot proves the report exists.

---

## What to say about it in an interview

Be ready for these three questions:

**"Walk me through your model."** — One fact table at order-line grain, five dimensions, single-direction relationships, a marked date table so time intelligence behaves. That sentence alone puts you ahead of most interns.

**"Why filter out the small discount bands?"** — Because the 11–15%, 16–20% and 20%+ bands contain only 1, 2 and 2 order lines. A −49% margin on two rows is noise. The 0%, 1–5% and 6–10% bands carry 756, 3,906 and 3,732 lines, and *those* show a real 4.8-point margin decline. Knowing when not to draw a conclusion is the actual skill.

**"What's the recommendation?"** — Two, both quantified: (1) cap routine discount at 5%, since 6–10% gives up ~4.8 margin points and pushes 54% of lines into a loss; (2) move Delivery Truck volume to Regular Air, since it costs 6× more ($45.35 vs $7.66) for an identical 2.04-day average and consumes 48% of shipping spend.
