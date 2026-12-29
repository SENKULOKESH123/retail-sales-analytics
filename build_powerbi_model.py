"""
build_powerbi_model.py — Emits a star schema for Power BI import.

fact_sales.csv  + dim_date / dim_customer / dim_product / dim_region / dim_shipmode
Surrogate integer keys so Power BI relationships are 1-to-many and single-direction.
"""

import os
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "data", "processed")
OUT = os.path.join(HERE, "powerbi")
os.makedirs(OUT, exist_ok=True)

df = pd.read_csv(os.path.join(P, "superstore_clean.csv"))
df["Order Date"] = pd.to_datetime(df["Order Date"])
df["Ship Date"] = pd.to_datetime(df["Ship Date"])

# ---------------- dim_date ----------------
start = df["Order Date"].min()
end = df["Ship Date"].max()
dates = pd.date_range(start, end, freq="D")
dim_date = pd.DataFrame({
    "DateKey": dates.strftime("%Y%m%d").astype(int),
    "Date": dates.strftime("%Y-%m-%d"),
    "Year": dates.year,
    "Quarter": dates.quarter,
    "MonthNumber": dates.month,
    "MonthName": dates.strftime("%b"),
    "MonthYear": dates.strftime("%Y-%m"),
    "DayOfWeek": dates.strftime("%a"),
    "IsWeekend": (dates.dayofweek >= 5).astype(int),
})
dim_date.to_csv(os.path.join(OUT, "dim_date.csv"), index=False)

# ---------------- dim_customer ----------------
# some customer names appear under >1 segment in the source; key on name only
# and take the modal segment so the dimension stays 1 row per customer
cust = (df.groupby("Customer Name")["Customer Segment"]
          .agg(lambda s: s.mode().iloc[0]).reset_index()
          .sort_values("Customer Name").reset_index(drop=True))
cust.insert(0, "CustomerKey", range(1, len(cust) + 1))
cust.columns = ["CustomerKey", "CustomerName", "CustomerSegment"]
cust.to_csv(os.path.join(OUT, "dim_customer.csv"), index=False)

# ---------------- dim_product ----------------
prod = df[["Product Name", "Product Category", "Product Sub-Category",
           "Product Container", "Product Base Margin"]] \
    .drop_duplicates(subset=["Product Name"]).sort_values("Product Name").reset_index(drop=True)
prod.insert(0, "ProductKey", range(1, len(prod) + 1))
prod.columns = ["ProductKey", "ProductName", "Category", "SubCategory",
                "Container", "BaseMargin"]
prod.to_csv(os.path.join(OUT, "dim_product.csv"), index=False)

# ---------------- dim_region ----------------
reg = df[["Region", "Province"]].drop_duplicates() \
    .sort_values(["Region", "Province"]).reset_index(drop=True)
reg.insert(0, "RegionKey", range(1, len(reg) + 1))
reg.columns = ["RegionKey", "Region", "Province"]
reg.to_csv(os.path.join(OUT, "dim_region.csv"), index=False)

# ---------------- dim_shipmode ----------------
sm = df[["Ship Mode", "Order Priority"]].drop_duplicates() \
    .sort_values(["Ship Mode", "Order Priority"]).reset_index(drop=True)
sm.insert(0, "ShipModeKey", range(1, len(sm) + 1))
sm.columns = ["ShipModeKey", "ShipMode", "OrderPriority"]
sm.to_csv(os.path.join(OUT, "dim_shipmode.csv"), index=False)

# ---------------- fact ----------------
ck = cust.set_index("CustomerName")["CustomerKey"]
pk = prod.set_index("ProductName")["ProductKey"]
rk = reg.set_index(["Region", "Province"])["RegionKey"]
sk = sm.set_index(["ShipMode", "OrderPriority"])["ShipModeKey"]

fact = pd.DataFrame({
    "RowID": df["Row ID"],
    "OrderID": df["Order ID"],
    "OrderDateKey": df["Order Date"].dt.strftime("%Y%m%d").astype(int),
    "ShipDateKey": df["Ship Date"].dt.strftime("%Y%m%d").astype(int),
    "CustomerKey": [ck.loc[a] for a in df["Customer Name"]],
    "ProductKey": [pk.loc[a] for a in df["Product Name"]],
    "RegionKey": [rk.loc[(a, b)] for a, b in zip(df["Region"], df["Province"])],
    "ShipModeKey": [sk.loc[(a, b)] for a, b in zip(df["Ship Mode"], df["Order Priority"])],
    "Quantity": df["Order Quantity"],
    "UnitPrice": df["Unit Price"],
    "Discount": df["Discount"],
    "Sales": df["Sales"],
    "Profit": df["Profit"],
    "ShippingCost": df["Shipping Cost"],
    "ShipDays": df["Ship Days"],
    "IsLoss": df["Is Loss"].astype(int),
})
fact.to_csv(os.path.join(OUT, "fact_sales.csv"), index=False)

print("star schema written to powerbi/")
for f, d in [("dim_date", dim_date), ("dim_customer", cust), ("dim_product", prod),
             ("dim_region", reg), ("dim_shipmode", sm), ("fact_sales", fact)]:
    print(f"  {f+'.csv':24s} {len(d):>6,} rows  {len(d.columns)} cols")

# integrity checks
assert fact["CustomerKey"].notna().all()
assert fact["ProductKey"].notna().all()
assert abs(fact["Sales"].sum() - df["Sales"].sum()) < 0.01
assert fact["CustomerKey"].nunique() == len(cust)
print("\nintegrity: all FKs resolved; fact Sales total matches source")
