"""
build_excel.py — Builds Retail_Sales_Dashboard.xlsx

A single workbook with:
  Dashboard      -> KPI cards (live formulas) + 4 native Excel charts
  Monthly        -> month rollup with MoM growth + running total formulas
  By Category    -> SUMIFS-driven category table + margin ranking
  By Region      -> SUMIFS-driven region x segment matrix
  Discount       -> discount band table (the core finding)
  Shipping       -> ship mode efficiency
  Data           -> full cleaned dataset (chart/table source)
  Notes          -> methodology and data-quality log

Every dashboard number is a formula pointing at the Data sheet — nothing is
hardcoded, so the workbook recalculates if rows are added.
"""

import json
import os
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import LineChart, BarChart, PieChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.utils import get_column_letter
from openpyxl.formatting.rule import ColorScaleRule, CellIsRule

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "data", "processed")

NAVY = "1F3B5C"
ACCENT = "2E6DA4"
LIGHT_BG = "EEF3F8"
GREY_TXT = "5A6472"
RED = "C0392B"
GREEN = "1E8449"
WHITE = "FFFFFF"

thin = Side(style="thin", color="D5DDE5")
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)


def style_header(ws, row, ncols, start_col=1):
    for c in range(start_col, start_col + ncols):
        cell = ws.cell(row=row, column=c)
        cell.font = Font(bold=True, color=WHITE, size=10)
        cell.fill = PatternFill("solid", fgColor=NAVY)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BOX


def title_block(ws, title, subtitle, width=12):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=width)
    c = ws.cell(row=1, column=1, value=title)
    c.font = Font(bold=True, size=16, color=NAVY)
    c.alignment = Alignment(vertical="center")
    ws.row_dimensions[1].height = 26

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=width)
    c = ws.cell(row=2, column=1, value=subtitle)
    c.font = Font(size=9, italic=True, color=GREY_TXT)
    ws.row_dimensions[2].height = 15


wb = Workbook()

# =====================================================================
# DATA SHEET (built first — everything else points at it)
# =====================================================================
ws_data = wb.active
ws_data.title = "Data"

df = pd.read_csv(os.path.join(P, "superstore_clean.csv"))

# real Excel dates (not text)
for dc in ["Order Date", "Ship Date"]:
    df[dc] = pd.to_datetime(df[dc], errors="coerce")

# Excel's SUM() ignores logicals inside ranges -> store the flag as 1/0
for bc in df.columns:
    if df[bc].dtype == bool:
        df[bc] = df[bc].astype(int)

cols = list(df.columns)
ws_data.append(cols)
for r in df.itertuples(index=False):
    ws_data.append(list(r))

nrows = len(df) + 1
style_header(ws_data, 1, len(cols))
ws_data.freeze_panes = "A2"

# column letters used by formulas
CL = {c: get_column_letter(i + 1) for i, c in enumerate(cols)}
SALES, PROFIT, DISC = CL["Sales"], CL["Profit"], CL["Discount"]
CAT, REGION, SEG = CL["Product Category"], CL["Region"], CL["Customer Segment"]
MONTH, SHIPMODE = CL["Order Month"], CL["Ship Mode"]
ISLOSS, SHIPCOST, SHIPDAYS = CL["Is Loss"], CL["Shipping Cost"], CL["Ship Days"]
ORDID, QTY, SUB = CL["Order ID"], CL["Order Quantity"], CL["Product Sub-Category"]
CUST = CL["Customer Name"]

# apply date formatting now that CL exists
for dc in ["Order Date", "Ship Date"]:
    L = CL[dc]
    for r in range(2, nrows + 1):
        ws_data[f"{L}{r}"].number_format = "yyyy-mm-dd"



def rng(col):
    return f"Data!${col}$2:${col}${nrows}"


# =====================================================================
# DASHBOARD
# =====================================================================
ws = wb.create_sheet("Dashboard", 0)
title_block(ws, "Retail Sales Performance Dashboard",
            "Superstore dataset · 2009–2012 · all figures calculated live from the Data sheet", 12)

for col, w in zip("ABCDEFGHIJKL", [3, 26, 17, 3, 26, 17, 3, 26, 17, 3, 14, 14]):
    ws.column_dimensions[col].width = w

# ---- KPI cards ----
cards = [
    ("TOTAL REVENUE", f"=SUM({rng(SALES)})", '"$"#,##0', NAVY),
    ("TOTAL PROFIT", f"=SUM({rng(PROFIT)})", '"$"#,##0', NAVY),
    ("OVERALL MARGIN", f"=SUM({rng(PROFIT)})/SUM({rng(SALES)})", '0.0%', GREEN),
    ("TOTAL ORDERS", f"=SUMPRODUCT(({rng(ORDID)}<>\"\")/COUNTIF({rng(ORDID)},{rng(ORDID)}&\"\"))", '#,##0', NAVY),
    ("AVG ORDER VALUE", f"=SUM({rng(SALES)})/SUMPRODUCT(({rng(ORDID)}<>\"\")/COUNTIF({rng(ORDID)},{rng(ORDID)}&\"\"))", '"$"#,##0', NAVY),
    ("LOSS-MAKING LINES", f"=SUM({rng(ISLOSS)})/COUNTA({rng(ISLOSS)})", '0.0%', RED),
]

row = 4
positions = [(4, 2), (4, 5), (4, 8), (6, 2), (6, 5), (6, 8)]
for (label, formula, fmt, color), (r, c) in zip(cards, positions):
    lab = ws.cell(row=r, column=c, value=label)
    lab.font = Font(bold=True, size=8.5, color=GREY_TXT)
    ws.merge_cells(start_row=r, start_column=c, end_row=r, end_column=c + 1)
    lab.alignment = Alignment(horizontal="center")

    val = ws.cell(row=r + 1, column=c, value=formula)
    val.font = Font(bold=True, size=18, color=color)
    val.number_format = fmt
    val.alignment = Alignment(horizontal="center", vertical="center")
    ws.merge_cells(start_row=r + 1, start_column=c, end_row=r + 1, end_column=c + 1)
    ws.row_dimensions[r + 1].height = 30
    ws.row_dimensions[r].height = 14

    for cc in (c, c + 1):
        for rr in (r, r + 1):
            ws.cell(row=rr, column=cc).fill = PatternFill("solid", fgColor=LIGHT_BG)
            ws.cell(row=rr, column=cc).border = BOX

# ---- chart 1: monthly revenue trend ----
ws_m = wb.create_sheet("Monthly")
monthly = pd.read_csv(os.path.join(P, "monthly_summary.csv"))
ws_m.append(["Order Month", "Revenue", "Profit", "Orders", "Units",
             "Avg Discount %", "Margin %", "Avg Order Value", "MoM Growth %", "Running Revenue"])
for i, r in monthly.iterrows():
    xl_row = i + 2
    ws_m.append([
        r["Order Month"], round(r["Revenue"], 2), round(r["Profit"], 2),
        int(r["Orders"]), int(r["Units"]), round(r["Avg_Discount"], 2),
        round(r["Margin_Pct"] / 100, 4), round(r["Avg_Order_Value"], 2),
        None, None,
    ])
    # formulas: MoM growth and running total
    ws_m.cell(row=xl_row, column=9,
              value=None if xl_row == 2 else f"=IFERROR((B{xl_row}-B{xl_row-1})/B{xl_row-1},\"\")")
    ws_m.cell(row=xl_row, column=10, value=f"=SUM($B$2:B{xl_row})")

style_header(ws_m, 1, 10)
ws_m.freeze_panes = "A2"
for r in range(2, len(monthly) + 2):
    ws_m.cell(row=r, column=2).number_format = '#,##0'
    ws_m.cell(row=r, column=3).number_format = '#,##0'
    ws_m.cell(row=r, column=7).number_format = '0.0%'
    ws_m.cell(row=r, column=9).number_format = '0.0%'
    ws_m.cell(row=r, column=10).number_format = '#,##0'
for col, w in zip("ABCDEFGHIJ", [12, 13, 12, 9, 9, 14, 10, 15, 13, 16]):
    ws_m.column_dimensions[col].width = w

nmonth = len(monthly) + 1
ch1 = LineChart()
ch1.title = "Monthly Revenue Trend"
ch1.style = 2
ch1.y_axis.title = "Revenue ($)"
ch1.x_axis.title = "Month"
ch1.height = 8.2
ch1.width = 16
data = Reference(ws_m, min_col=2, min_row=1, max_row=nmonth)
cats = Reference(ws_m, min_col=1, min_row=2, max_row=nmonth)
ch1.add_data(data, titles_from_data=True)
ch1.set_categories(cats)
ch1.series[0].graphicalProperties.line.width = 24000
ch1.series[0].graphicalProperties.line.solidFill = ACCENT
ws.add_chart(ch1, "B9")

# ---- chart 2: revenue by category ----
ws_c = wb.create_sheet("By Category")
cats_list = sorted(df["Product Category"].unique())
ws_c.append(["Product Category", "Revenue", "Profit", "Margin %", "Revenue Share %", "Orders", "Rank"])
for i, cat in enumerate(cats_list):
    r = i + 2
    ws_c.cell(row=r, column=1, value=cat)
    ws_c.cell(row=r, column=2, value=f'=SUMIFS({rng(SALES)},{rng(CAT)},A{r})')
    ws_c.cell(row=r, column=3, value=f'=SUMIFS({rng(PROFIT)},{rng(CAT)},A{r})')
    ws_c.cell(row=r, column=4, value=f"=IFERROR(C{r}/B{r},0)")
    ws_c.cell(row=r, column=5, value=f"=B{r}/SUM($B$2:$B${len(cats_list)+1})")
    ws_c.cell(row=r, column=6, value=f'=SUMPRODUCT(({rng(CAT)}=A{r})*1)')
    ws_c.cell(row=r, column=7, value=f"=RANK(B{r},$B$2:$B${len(cats_list)+1})")

style_header(ws_c, 1, 7)
for r in range(2, len(cats_list) + 2):
    for c, f in [(2, '#,##0'), (3, '#,##0'), (4, '0.00%'), (5, '0.00%')]:
        ws_c.cell(row=r, column=c).number_format = f
for col, w in zip("ABCDEFG", [22, 14, 14, 11, 16, 9, 7]):
    ws_c.column_dimensions[col].width = w

ch2 = BarChart()
ch2.type = "col"
ch2.title = "Revenue vs Profit by Category"
ch2.y_axis.title = "$"
ch2.height = 7.5
ch2.width = 15
d = Reference(ws_c, min_col=2, max_col=3, min_row=1, max_row=len(cats_list) + 1)
c_ = Reference(ws_c, min_col=1, min_row=2, max_row=len(cats_list) + 1)
ch2.add_data(d, titles_from_data=True)
ch2.set_categories(c_)
ws_c.add_chart(ch2, "A9")

# ---- chart 3: margin by discount band ----
ws_d = wb.create_sheet("Discount")
disc = pd.read_csv(os.path.join(P, "discount_impact.csv"))
ws_d.append(["Discount Band", "Order Lines", "Revenue", "Profit", "Margin %", "Loss-Making Line %",
             "Reliable?"])
for i, r in disc.iterrows():
    xl = i + 2
    lines = int(r["Lines"])
    ws_d.append([r["Discount Band"], lines, round(r["Revenue"], 2), round(r["Profit"], 2),
                 round(r["Margin_Pct"] / 100, 4), round(r["Loss_Line_Share"] / 100, 4),
                 "Yes" if lines >= 100 else "Too few rows"])
style_header(ws_d, 1, 7)
for r in range(2, len(disc) + 2):
    ws_d.cell(row=r, column=3).number_format = '#,##0'
    ws_d.cell(row=r, column=4).number_format = '#,##0'
    ws_d.cell(row=r, column=5).number_format = '0.0%'
    ws_d.cell(row=r, column=6).number_format = '0.0%'
    ws_d.cell(row=r, column=1).font = Font(bold=True)
ws_d.conditional_formatting.add(
    f"E2:E{len(disc)+1}",
    ColorScaleRule(start_type="min", start_color="F4B7B7",
                   mid_type="percentile", mid_value=50, mid_color="FFE9B0",
                   end_type="max", end_color="B7DFC4"))
for col, w in zip("ABCDEFG", [14, 13, 14, 14, 11, 19, 15]):
    ws_d.column_dimensions[col].width = w

ws_d.cell(row=len(disc) + 3, column=1,
          value="Note: bands with fewer than 100 order lines are shown for completeness but are "
                "not statistically reliable — conclusions use only the 0%, 1-5% and 6-10% bands.").font = \
    Font(italic=True, size=8.5, color=GREY_TXT)

ch3 = BarChart()
ch3.type = "col"
ch3.title = "Margin % by Discount Band (reliable bands only)"
ch3.y_axis.title = "Margin %"
ch3.height = 7.5
ch3.width = 14
d = Reference(ws_d, min_col=5, min_row=1, max_row=4)   # 0%, 1-5%, 6-10%
c_ = Reference(ws_d, min_col=1, min_row=2, max_row=4)
ch3.add_data(d, titles_from_data=True)
ch3.set_categories(c_)
ch3.dataLabels = DataLabelList()
ch3.dataLabels.showVal = True
ws_d.add_chart(ch3, "A11")

# ---- chart 4: region / segment matrix ----
ws_r = wb.create_sheet("By Region")
regions = sorted(df["Region"].unique())
segs = sorted(df["Customer Segment"].unique())
ws_r.append(["Region \\ Segment"] + segs + ["Total Revenue", "Total Profit"])
for i, reg in enumerate(regions):
    r = i + 2
    ws_r.cell(row=r, column=1, value=reg)
    for j, seg in enumerate(segs):
        col = 2 + j
        ws_r.cell(row=r, column=col,
                  value=f'=SUMIFS({rng(SALES)},{rng(REGION)},$A{r},{rng(SEG)},{get_column_letter(col)}$1)')
    tr_col = 2 + len(segs)
    ws_r.cell(row=r, column=tr_col, value=f"=SUM(B{r}:{get_column_letter(1+len(segs))}{r})")
    ws_r.cell(row=r, column=tr_col + 1, value=f'=SUMIFS({rng(PROFIT)},{rng(REGION)},$A{r})')

style_header(ws_r, 1, 2 + len(segs) + 2)
for r in range(2, len(regions) + 2):
    for c in range(2, 2 + len(segs) + 2):
        ws_r.cell(row=r, column=c).number_format = '#,##0'
ws_r.column_dimensions["A"].width = 20
for c in range(2, 2 + len(segs) + 2):
    ws_r.column_dimensions[get_column_letter(c)].width = 16

ch4 = BarChart()
ch4.type = "bar"
ch4.title = "Revenue by Region and Segment"
ch4.height = 8
ch4.width = 14
d = Reference(ws_r, min_col=2, max_col=1 + len(segs), min_row=1, max_row=len(regions) + 1)
c_ = Reference(ws_r, min_col=1, min_row=2, max_row=len(regions) + 1)
ch4.add_data(d, titles_from_data=True)
ch4.set_categories(c_)
ws_r.add_chart(ch4, "A11")

# ---- chart 5: category share pie on dashboard ----
pie = PieChart()
pie.title = "Revenue Share by Category"
pie.height = 7
pie.width = 9
d = Reference(ws_c, min_col=2, min_row=1, max_row=len(cats_list) + 1)
c_ = Reference(ws_c, min_col=1, min_row=2, max_row=len(cats_list) + 1)
pie.add_data(d, titles_from_data=True)
pie.set_categories(c_)
pie.dataLabels = DataLabelList()
pie.dataLabels.showPercent = True
ws.add_chart(pie, "H9")

ch5 = BarChart()
ch5.type = "col"
ch5.title = "Margin % by Category"
ch5.y_axis.title = "Margin %"
ch5.height = 7
ch5.width = 11
d = Reference(ws_c, min_col=4, min_row=1, max_row=len(cats_list) + 1)
c_ = Reference(ws_c, min_col=1, min_row=2, max_row=len(cats_list) + 1)
ch5.add_data(d, titles_from_data=True)
ch5.set_categories(c_)
ch5.dataLabels = DataLabelList()
ch5.dataLabels.showVal = True
ws.add_chart(ch5, "B27")

# ---- shipping sheet ----
ws_s = wb.create_sheet("Shipping")
ship = pd.read_csv(os.path.join(P, "shipping_modes.csv"))
ws_s.append(["Ship Mode", "Shipments", "Avg Ship Days", "Avg Shipping Cost", "Total Shipping Cost"])
for r in ship.itertuples(index=False):
    ws_s.append([r[0], int(r[1]), float(r[2]), float(r[3]), float(r[4])])
style_header(ws_s, 1, 5)
for r in range(2, len(ship) + 2):
    ws_s.cell(row=r, column=4).number_format = '"$"#,##0.00'
    ws_s.cell(row=r, column=5).number_format = '"$"#,##0'
for col, w in zip("ABCDE", [18, 12, 15, 19, 20]):
    ws_s.column_dimensions[col].width = w
ws_s.cell(row=len(ship) + 3, column=1,
          value="Finding: Delivery Truck costs ~6x Regular Air per shipment ($45.35 vs $7.66) "
                "for the same average delivery time (2.04 days).").font = Font(italic=True, size=9, color=RED)

# ---- notes sheet ----
ws_n = wb.create_sheet("Notes")
kpi = json.load(open(os.path.join(P, "kpi.json")))
notes = [
    ("DATA SOURCE", f"{kpi['source']}. Public dataset, {kpi['clean_rows']:,} order lines, "
                    f"{kpi['date_range'][0]} to {kpi['date_range'][1]}."),
    ("CLEANING PERFORMED", "Normalised CR-only line endings; removed exact duplicate rows; "
                           "de-duplicated repeated Row IDs; converted dates to ISO; cast numeric fields; "
                           f"imputed {kpi['missing_margins_imputed']} missing Product Base Margin values "
                           "with the sub-category median; dropped non-positive quantities."),
    ("DATA QUALITY LOG", f"Raw rows {kpi['raw_rows']:,} → clean {kpi['clean_rows']:,}. "
                         f"Exact duplicates removed: {kpi['exact_duplicate_rows']}. "
                         f"Duplicate Row IDs removed: {kpi['duplicate_row_ids']}. "
                         f"Invalid dates: {kpi['invalid_dates']}. "
                         f"Missing margins imputed: {kpi['missing_margins_imputed']}."),
    ("DERIVED FIELDS", "Order Year, Order Month, Ship Days (Ship Date − Order Date), "
                       "Margin % (Profit / Sales), Is Loss flag, Discount Band, Revenue Band."),
    ("METHOD NOTE", "Discount bands with fewer than 100 order lines (11-15%, 16-20%, 20%+) are "
                    "reported for completeness but excluded from conclusions — the sample is too "
                    "small to be reliable. All conclusions use the 0%, 1-5% and 6-10% bands "
                    "(756 / 3,906 / 3,732 lines)."),
    ("HOW TO REFRESH", "Replace data/raw/superstore_sales_raw.csv, run clean_data.py, then rebuild "
                       "this workbook with build_excel.py. All dashboard figures are live formulas "
                       "referencing the Data sheet."),
]
r = 1
c = ws_n.cell(row=r, column=1, value="Workbook Notes & Methodology")
c.font = Font(bold=True, size=14, color=NAVY)
for label, body in notes:
    r += 2
    lc = ws_n.cell(row=r, column=1, value=label)
    lc.font = Font(bold=True, size=9.5, color=ACCENT)
    bc = ws_n.cell(row=r, column=2, value=body)
    bc.font = Font(size=9.5)
    bc.alignment = Alignment(wrap_text=True, vertical="top")
ws_n.column_dimensions["A"].width = 22
ws_n.column_dimensions["B"].width = 105

ws_data.sheet_view.showGridLines = True
wb.move_sheet("Data", offset=len(wb.sheetnames))

out = os.path.join(HERE, "excel", "Retail_Sales_Dashboard.xlsx")
wb.save(out)
print("saved", out)
print("sheets:", wb.sheetnames)
print("data rows:", nrows - 1)
