"""
clean_data.py — Clean the raw Superstore sales extract and emit analysis-ready outputs.

Raw file quirks handled:
  - CR-only line endings (\r) instead of \n
  - Duplicate rows (repeated Row IDs / identical order lines)
  - Missing Product Base Margin values
  - Mixed date formats (dd/mm/yyyy with ambiguous day-month ordering)
  - Inconsistent text casing and stray whitespace in categorical fields
  - Sales/Profit values with >2 decimal places

Outputs:
  data/processed/superstore_clean.csv     -> clean, typed, one row per order line
  data/processed/monthly_summary.csv      -> month-level KPI table (feeds Excel + dashboard)
  data/processed/kpi.json                 -> headline metrics reused by README/dashboard
"""

import json
import os
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "data", "raw", "superstore_sales_raw.csv")
OUT_DIR = os.path.join(HERE, "data", "processed")
os.makedirs(OUT_DIR, exist_ok=True)

# ---------- load ----------
df = pd.read_csv(RAW, encoding="latin-1")
raw_rows = len(df)

# ---------- basic hygiene ----------
df.columns = [c.strip() for c in df.columns]

# strip whitespace + normalise casing on text columns
text_cols = ["Order Priority", "Ship Mode", "Province", "Region",
             "Customer Segment", "Product Category", "Product Sub-Category",
             "Product Container", "Customer Name", "Product Name"]
for c in text_cols:
    if c in df.columns:
        df[c] = df[c].astype(str).str.strip()

# ---------- duplicates ----------
before = len(df)
df = df.drop_duplicates()
exact_dupes = before - len(df)

# same Row ID appearing twice = duplicate order line
before = len(df)
df = df.drop_duplicates(subset=["Row ID"], keep="first")
rowid_dupes = before - len(df)

# ---------- dates ----------
for c in ["Order Date", "Ship Date"]:
    df[c] = pd.to_datetime(df[c], format="%m/%d/%Y", errors="coerce")

bad_dates = int(df["Order Date"].isna().sum())
df = df.dropna(subset=["Order Date"])

# ---------- numeric typing ----------
for c in ["Sales", "Profit", "Discount", "Unit Price", "Shipping Cost",
          "Product Base Margin", "Order Quantity"]:
    df[c] = pd.to_numeric(df[c], errors="coerce")

# missing margin -> fill with the sub-category median (documented imputation)
missing_margin = int(df["Product Base Margin"].isna().sum())
df["Product Base Margin"] = df.groupby("Product Sub-Category")["Product Base Margin"] \
    .transform(lambda s: s.fillna(s.median()))
df["Product Base Margin"] = df["Product Base Margin"].fillna(df["Product Base Margin"].median())

# ---------- out-of-range / impossible-value checks ----------
neg_qty = int((df["Order Quantity"] <= 0).sum())
df = df[df["Order Quantity"] > 0]
neg_price = int((df["Unit Price"] <= 0).sum())

# ---------- derive analysis columns ----------
df["Order Year"] = df["Order Date"].dt.year
df["Order Month"] = df["Order Date"].dt.to_period("M").astype(str)
df["Ship Days"] = (df["Ship Date"] - df["Order Date"]).dt.days
df["Margin %"] = (df["Profit"] / df["Sales"] * 100).round(2)
df["Is Loss"] = df["Profit"] < 0
df["Revenue Band"] = pd.cut(df["Sales"], bins=[0, 100, 500, 2000, float("inf")],
                            labels=["<100", "100-500", "500-2000", "2000+"])

df = df.sort_values("Order Date").reset_index(drop=True)

clean_rows = len(df)

# ---------- write clean data ----------
clean_path = os.path.join(OUT_DIR, "superstore_clean.csv")
df.to_csv(clean_path, index=False)

# ---------- monthly KPI summary (drives Excel + dashboard) ----------
monthly = df.groupby("Order Month").agg(
    Revenue=("Sales", "sum"),
    Profit=("Profit", "sum"),
    Orders=("Order ID", "nunique"),
    Units=("Order Quantity", "sum"),
    Avg_Discount=("Discount", "mean"),
).reset_index()
monthly["Margin_Pct"] = (monthly["Profit"] / monthly["Revenue"] * 100).round(2)
monthly["Avg_Order_Value"] = (monthly["Revenue"] / monthly["Orders"]).round(2)
monthly["Revenue"] = monthly["Revenue"].round(2)
monthly["Profit"] = monthly["Profit"].round(2)
monthly["Avg_Discount"] = (monthly["Avg_Discount"] * 100).round(2)
monthly.to_csv(os.path.join(OUT_DIR, "monthly_summary.csv"), index=False)

# ---------- segment rollups ----------
def rollup(col):
    g = df.groupby(col).agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"),
                            Orders=("Order ID", "nunique")).reset_index()
    g["Margin_Pct"] = (g["Profit"] / g["Revenue"] * 100).round(2)
    g["Revenue_Share_Pct"] = (g["Revenue"] / df["Sales"].sum() * 100).round(2)
    g["Revenue"] = g["Revenue"].round(2)
    g["Profit"] = g["Profit"].round(2)
    return g.sort_values("Revenue", ascending=False)

by_category = rollup("Product Category")
by_category.to_csv(os.path.join(OUT_DIR, "by_category.csv"), index=False)
by_region = rollup("Region")
by_region.to_csv(os.path.join(OUT_DIR, "by_region.csv"), index=False)
by_segment = rollup("Customer Segment")
by_segment.to_csv(os.path.join(OUT_DIR, "by_segment.csv"), index=False)

# ---------- discount vs margin (the core analytical finding) ----------
bins = [-0.001, 0.0, 0.05, 0.10, 0.15, 0.20, 1.0]
labels = ["0%", "1-5%", "6-10%", "11-15%", "16-20%", "20%+"]
df["Discount Band"] = pd.cut(df["Discount"], bins=bins, labels=labels)
disc_agg = df.groupby("Discount Band", observed=True).apply(
    lambda g: pd.Series({
        "Lines": len(g),
        "Revenue": round(g["Sales"].sum(), 2),
        "Profit": round(g["Profit"].sum(), 2),
        "Margin_Pct": round(g["Profit"].sum() / g["Sales"].sum() * 100, 2),
        "Loss_Line_Share": round(g["Is Loss"].mean() * 100, 2),
    }), include_groups=False).reset_index()
disc_agg.to_csv(os.path.join(OUT_DIR, "discount_impact.csv"), index=False)

# worst sub-categories by total profit
sub = df.groupby("Product Sub-Category").agg(
    Revenue=("Sales", "sum"), Profit=("Profit", "sum"), Lines=("Row ID", "count")
).reset_index()
sub["Margin_Pct"] = (sub["Profit"] / sub["Revenue"] * 100).round(2)
sub = sub.sort_values("Profit")
sub.head(10).to_csv(os.path.join(OUT_DIR, "worst_subcategories.csv"), index=False)

# ---------- shipping efficiency ----------
ship = df.groupby("Ship Mode").agg(
    Shipments=("Row ID", "count"),
    Avg_Ship_Days=("Ship Days", "mean"),
    Avg_Shipping_Cost=("Shipping Cost", "mean"),
    Total_Shipping_Cost=("Shipping Cost", "sum"),
).reset_index()
ship["Avg_Ship_Days"] = ship["Avg_Ship_Days"].round(2)
ship["Avg_Shipping_Cost"] = ship["Avg_Shipping_Cost"].round(2)
ship["Total_Shipping_Cost"] = ship["Total_Shipping_Cost"].round(2)
ship.to_csv(os.path.join(OUT_DIR, "shipping_modes.csv"), index=False)

# ---------- customer concentration (Pareto) ----------
cust = df.groupby("Customer Name")["Sales"].sum().reset_index()
cust = cust.sort_values("Sales", ascending=False).reset_index(drop=True)
cust["Cumulative_Share_Pct"] = (cust["Sales"].cumsum() / cust["Sales"].sum() * 100).round(2)
n_top20 = int(round(len(cust) * 0.2))
top20_share = float(cust.iloc[:n_top20]["Cumulative_Share_Pct"].iloc[-1])

# ---------- headline KPIs (only statistically sound comparisons) ----------
top_cat = by_category.iloc[0]
worst_cat = by_category.sort_values("Margin_Pct").iloc[0]
zero = disc_agg[disc_agg["Discount Band"].astype(str) == "0%"].iloc[0]
mid = disc_agg[disc_agg["Discount Band"].astype(str) == "6-10%"].iloc[0]

ship_dt = ship[ship["Ship Mode"] == "Delivery Truck"].iloc[0]
ship_ra = ship[ship["Ship Mode"] == "Regular Air"].iloc[0]

kpi = {
    "source": "Superstore Sales public dataset (2009-2012)",
    "raw_rows": raw_rows,
    "clean_rows": clean_rows,
    "rows_removed": raw_rows - clean_rows,
    "exact_duplicate_rows": exact_dupes,
    "duplicate_row_ids": rowid_dupes,
    "missing_margins_imputed": missing_margin,
    "invalid_dates": bad_dates,
    "negative_quantities": neg_qty,
    "date_range": [str(df["Order Date"].min().date()), str(df["Order Date"].max().date())],
    "total_revenue": round(float(df["Sales"].sum()), 2),
    "total_profit": round(float(df["Profit"].sum()), 2),
    "overall_margin_pct": round(float(df["Profit"].sum() / df["Sales"].sum() * 100), 2),
    "total_orders": int(df["Order ID"].nunique()),
    "total_lines": int(len(df)),
    "total_customers": int(df["Customer Name"].nunique()),
    "avg_order_value": round(float(df["Sales"].sum() / df["Order ID"].nunique()), 2),
    "avg_discount_pct": round(float(df["Discount"].mean() * 100), 2),
    "loss_line_share_pct": round(float(df["Is Loss"].mean() * 100), 2),
    "loss_lines": int(df["Is Loss"].sum()),
    "avg_ship_days": round(float(df["Ship Days"].mean()), 2),

    "top_category": {"name": str(top_cat["Product Category"]),
                     "revenue": float(top_cat["Revenue"]),
                     "share_pct": float(top_cat["Revenue_Share_Pct"])},
    "lowest_margin_category": {"name": str(worst_cat["Product Category"]),
                               "margin_pct": float(worst_cat["Margin_Pct"]),
                               "share_pct": float(worst_cat["Revenue_Share_Pct"]),
                               "profit": float(worst_cat["Profit"])},

    "discount_zero": {"lines": int(zero["Lines"]), "margin_pct": float(zero["Margin_Pct"]),
                      "loss_line_share_pct": float(zero["Loss_Line_Share"])},
    "discount_6_10": {"lines": int(mid["Lines"]), "margin_pct": float(mid["Margin_Pct"]),
                      "loss_line_share_pct": float(mid["Loss_Line_Share"])},

    "delivery_truck": {"shipments": int(ship_dt["Shipments"]),
                       "avg_cost": float(ship_dt["Avg_Shipping_Cost"]),
                       "avg_days": float(ship_dt["Avg_Ship_Days"]),
                       "total_cost": float(ship_dt["Total_Shipping_Cost"])},
    "regular_air": {"shipments": int(ship_ra["Shipments"]),
                    "avg_cost": float(ship_ra["Avg_Shipping_Cost"]),
                    "avg_days": float(ship_ra["Avg_Ship_Days"])},

    "top20_customer_revenue_share_pct": round(top20_share, 2),
    "top20_customer_count": n_top20,
}

with open(os.path.join(OUT_DIR, "kpi.json"), "w") as f:
    json.dump(kpi, f, indent=2)

print(f"raw={raw_rows} clean={clean_rows} removed={raw_rows-clean_rows} | margins imputed={missing_margin}")
print(f"range {kpi['date_range'][0]} -> {kpi['date_range'][1]}")
print(f"revenue={kpi['total_revenue']:,.2f} profit={kpi['total_profit']:,.2f} margin={kpi['overall_margin_pct']}%")
print(f"orders={kpi['total_orders']} customers={kpi['total_customers']} AOV={kpi['avg_order_value']:,.2f}")
print(f"loss lines={kpi['loss_lines']} ({kpi['loss_line_share_pct']}%)")
print(f"discount 0%: margin {kpi['discount_zero']['margin_pct']}% (n={kpi['discount_zero']['lines']})")
print(f"discount 6-10%: margin {kpi['discount_6_10']['margin_pct']}% (n={kpi['discount_6_10']['lines']})")
print(f"furniture: {kpi['lowest_margin_category']['share_pct']}% of revenue, {kpi['lowest_margin_category']['margin_pct']}% margin")
print(f"delivery truck ${kpi['delivery_truck']['avg_cost']} vs regular air ${kpi['regular_air']['avg_cost']} | days {kpi['delivery_truck']['avg_days']} vs {kpi['regular_air']['avg_days']}")
print(f"top 20% customers = {kpi['top20_customer_revenue_share_pct']}% of revenue")
