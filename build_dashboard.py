"""
build_dashboard.py — Generates dashboard/index.html

A single self-contained, offline-capable interactive dashboard:
  - no external CDNs, fonts, or images (the whole thing is one file)
  - charts drawn as inline SVG by vanilla JS
  - interactive: category filter, metric toggle, hover tooltips, month range
"""

import json
import os
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "data", "processed")

kpi = json.load(open(os.path.join(P, "kpi.json")))
monthly_cat = pd.read_csv(os.path.join(P, "monthly_by_category.csv"))
by_cat = pd.read_csv(os.path.join(P, "by_category.csv"))
disc = pd.read_csv(os.path.join(P, "discount_impact.csv"))
ship = pd.read_csv(os.path.join(P, "shipping_modes.csv"))
rs = pd.read_csv(os.path.join(P, "region_segment.csv"))

payload = {
    "kpi": kpi,
    "monthlyByCategory": monthly_cat.to_dict("records"),
    "byCategory": by_cat.to_dict("records"),
    "discount": disc.to_dict("records"),
    "shipping": ship.to_dict("records"),
    "regionSegment": rs.to_dict("records"),
}

DATA_JSON = json.dumps(payload, separators=(",", ":"))

HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Retail Sales Dashboard — Superstore 2009-2012</title>
<style>
  :root{
    --navy:#1f3b5c; --accent:#2e6da4; --accent2:#3f9c8f;
    --red:#c0392b; --green:#1e8449; --amber:#d68910;
    --bg:#f4f7fa; --card:#ffffff; --line:#e1e8ef; --txt:#1c2733; --mut:#6b7885;
  }
  *{box-sizing:border-box;}
  body{
    margin:0; background:var(--bg); color:var(--txt);
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
    font-size:14px; line-height:1.5;
  }
  .wrap{max-width:1180px; margin:0 auto; padding:26px 20px 60px;}
  header{border-bottom:3px solid var(--navy); padding-bottom:14px; margin-bottom:22px;}
  h1{margin:0 0 4px; font-size:25px; font-weight:700; color:var(--navy); letter-spacing:-.3px;}
  .sub{color:var(--mut); font-size:13px;}
  .kpis{display:grid; grid-template-columns:repeat(auto-fit,minmax(165px,1fr)); gap:12px; margin-bottom:24px;}
  .kpi{background:var(--card); border:1px solid var(--line); border-radius:9px; padding:14px 15px;
       border-top:3px solid var(--accent);}
  .kpi .lab{font-size:10.5px; font-weight:700; letter-spacing:.7px; color:var(--mut);
            text-transform:uppercase; margin-bottom:7px;}
  .kpi .val{font-size:23px; font-weight:700; color:var(--navy); letter-spacing:-.5px;}
  .kpi .note{font-size:11px; color:var(--mut); margin-top:4px;}
  .kpi.warn{border-top-color:var(--red);} .kpi.warn .val{color:var(--red);}
  .kpi.good{border-top-color:var(--green);} .kpi.good .val{color:var(--green);}
  .panel{background:var(--card); border:1px solid var(--line); border-radius:9px;
         padding:18px 18px 12px; margin-bottom:18px;}
  .panel h2{margin:0 0 3px; font-size:15px; font-weight:700; color:var(--navy);}
  .panel .hint{color:var(--mut); font-size:12px; margin-bottom:12px;}
  .grid2{display:grid; grid-template-columns:1fr 1fr; gap:18px;}
  @media(max-width:820px){.grid2{grid-template-columns:1fr;}}
  .controls{display:flex; gap:8px; flex-wrap:wrap; margin-bottom:12px; align-items:center;}
  button.chip{
    border:1px solid var(--line); background:#fff; color:var(--txt); border-radius:20px;
    padding:5px 13px; font-size:12px; cursor:pointer; font-family:inherit; transition:.12s;
  }
  button.chip:hover{border-color:var(--accent); color:var(--accent);}
  button.chip.on{background:var(--navy); color:#fff; border-color:var(--navy); font-weight:600;}
  .ctl-lab{font-size:11px; color:var(--mut); font-weight:700; letter-spacing:.5px;
           text-transform:uppercase; margin-right:2px;}
  svg{display:block; width:100%; height:auto; overflow:visible;}
  .lbl{font-size:10.5px; fill:var(--mut);}
  .lbl-b{font-size:11px; fill:var(--txt); font-weight:600;}
  .ax{stroke:var(--line); stroke-width:1;}
  .grid-l{stroke:var(--line); stroke-width:1; stroke-dasharray:2 3;}
  .bar{transition:opacity .12s; cursor:pointer;}
  .bar:hover{opacity:.78;}
  #tip{
    position:fixed; pointer-events:none; background:#12212f; color:#fff; padding:7px 10px;
    border-radius:6px; font-size:12px; opacity:0; transition:opacity .1s; z-index:99;
    white-space:nowrap; box-shadow:0 4px 14px rgba(0,0,0,.22);
  }
  table{border-collapse:collapse; width:100%; font-size:12.5px;}
  th,td{padding:7px 9px; text-align:left; border-bottom:1px solid var(--line);}
  th{background:var(--navy); color:#fff; font-size:11px; font-weight:600;
     letter-spacing:.4px; text-transform:uppercase;}
  td.num{text-align:right; font-variant-numeric:tabular-nums;}
  tr:hover td{background:#f7fafd;}
  .flag{font-size:10.5px; color:var(--mut); font-style:italic;}
  .flag.bad{color:var(--red); font-style:normal; font-weight:600;}
  .foot{color:var(--mut); font-size:11.5px; margin-top:22px; padding-top:14px;
        border-top:1px solid var(--line);}
  .legend{display:flex; gap:14px; flex-wrap:wrap; font-size:11.5px; color:var(--mut); margin-top:8px;}
  .legend i{display:inline-block; width:10px; height:10px; border-radius:2px; margin-right:5px;}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>Retail Sales Performance Dashboard</h1>
    <div class="sub">Superstore sales data &middot; 2009&ndash;2012 &middot; 8,399 order lines &middot; 795 customers
      &middot; every figure recalculated from the cleaned dataset</div>
  </header>

  <div class="kpis" id="kpis"></div>

  <div class="panel">
    <h2>Monthly revenue trend</h2>
    <div class="hint">Filter by category and switch the metric. Hover a point for the exact value.</div>
    <div class="controls">
      <span class="ctl-lab">Category</span>
      <button class="chip on" data-cat="all">All categories</button>
      <button class="chip" data-cat="Technology">Technology</button>
      <button class="chip" data-cat="Furniture">Furniture</button>
      <button class="chip" data-cat="Office Supplies">Office Supplies</button>
    </div>
    <div class="controls">
      <span class="ctl-lab">Metric</span>
      <button class="chip on" data-metric="revenue">Revenue</button>
      <button class="chip" data-metric="avg">Avg per month</button>
    </div>
    <div id="trend"></div>
    <div class="legend" id="trend-legend"></div>
  </div>

  <div class="grid2">
    <div class="panel">
      <h2>Revenue vs profit by category</h2>
      <div class="hint">Furniture carries a third of revenue but almost none of the profit.</div>
      <div id="catChart"></div>
    </div>
    <div class="panel">
      <h2>Margin % by discount band</h2>
      <div class="hint">Bands with under 100 rows are excluded &mdash; too few to trust.</div>
      <div id="discChart"></div>
    </div>
  </div>

  <div class="panel">
    <h2>Discount impact detail</h2>
    <div class="hint">The core finding: margin falls by roughly 5 points once discount reaches 6&ndash;10%.</div>
    <div id="discTable"></div>
  </div>

  <div class="grid2">
    <div class="panel">
      <h2>Revenue by region and segment</h2>
      <div class="hint">Darker cell = more revenue.</div>
      <div id="heat"></div>
    </div>
    <div class="panel">
      <h2>Shipping cost vs delivery time</h2>
      <div class="hint">Delivery Truck costs about six times Regular Air for the same delivery time.</div>
      <div id="shipChart"></div>
      <div id="shipTable"></div>
    </div>
  </div>

  <div class="foot">
    Built from the public Superstore sales dataset. Cleaning steps, SQL queries and methodology are in the
    repository README. Charts rendered as inline SVG with no external dependencies.
  </div>
</div>
<div id="tip"></div>

<script>
const D = __DATA__;

const fmtMoney = v => "$" + Math.round(v).toLocaleString("en-US");
const fmtMoneyShort = v => v >= 1e6 ? "$" + (v/1e6).toFixed(2) + "M"
                        : v >= 1e3 ? "$" + (v/1e3).toFixed(0) + "K" : "$" + Math.round(v);
const fmtPct = v => v.toFixed(1) + "%";

/* ---------- tooltip ---------- */
const tip = document.getElementById("tip");
function showTip(e, html){
  tip.innerHTML = html; tip.style.opacity = 1;
  tip.style.left = Math.min(e.clientX + 14, window.innerWidth - 190) + "px";
  tip.style.top  = (e.clientY - 42) + "px";
}
function hideTip(){ tip.style.opacity = 0; }
function bindTips(root){
  root.querySelectorAll("[data-tip]").forEach(el=>{
    el.addEventListener("mousemove", e=> showTip(e, el.getAttribute("data-tip")));
    el.addEventListener("mouseleave", hideTip);
  });
}

/* ---------- KPI cards ---------- */
(function(){
  const k = D.kpi;
  const cards = [
    {lab:"Total revenue", val:fmtMoneyShort(k.total_revenue), note:fmtMoney(k.total_revenue), cls:""},
    {lab:"Total profit", val:fmtMoneyShort(k.total_profit), note:"across " + k.total_orders.toLocaleString() + " orders", cls:""},
    {lab:"Overall margin", val:fmtPct(k.overall_margin_pct), note:"profit / revenue", cls:"good"},
    {lab:"Avg order value", val:"$" + Math.round(k.avg_order_value).toLocaleString(), note:k.total_customers + " customers", cls:""},
    {lab:"Loss-making lines", val:fmtPct(k.loss_line_share_pct), note:k.loss_lines.toLocaleString() + " of " + k.total_lines.toLocaleString() + " lines", cls:"warn"},
    {lab:"Top 20% of customers", val:fmtPct(k.top20_customer_revenue_share_pct), note:"of total revenue", cls:""}
  ];
  document.getElementById("kpis").innerHTML = cards.map(c=>
    `<div class="kpi ${c.cls}"><div class="lab">${c.lab}</div>
     <div class="val">${c.val}</div><div class="note">${c.note}</div></div>`).join("");
})();

/* ---------- monthly trend ---------- */
let TREND_CAT = "all", TREND_METRIC = "revenue";
const CATS = ["Technology","Furniture","Office Supplies"];
const CAT_COLOR = {"Technology":"#2e6da4","Furniture":"#d68910","Office Supplies":"#3f9c8f","all":"#1f3b5c"};

function months(){ return [...new Set(D.monthlyByCategory.map(r=>r.month))].sort(); }
function seriesFor(cat){
  const ms = months();
  return ms.map(m=>{
    const rows = D.monthlyByCategory.filter(r=>r.month===m && (cat==="all"||r.category===cat));
    return {month:m, value: rows.reduce((s,r)=>s+r.revenue,0)};
  });
}

function drawTrend(){
  const host = document.getElementById("trend");
  const ms = months();
  const catList = TREND_CAT === "all" ? CATS : [TREND_CAT];
  const W = 1100, H = 300, PADL = 62, PADR = 14, PADT = 14, PADB = 34;
  const iw = W - PADL - PADR, ih = H - PADT - PADB;

  const allSeries = catList.map(c=>({cat:c, pts:seriesFor(c)}));
  let maxV = 0;
  allSeries.forEach(s=> s.pts.forEach(p=> maxV = Math.max(maxV, p.value)));
  if(TREND_METRIC === "avg"){
    allSeries.forEach(s=>{ const n=s.pts.length; s.pts = s.pts.map(p=>({month:p.month, value:p.value/n})); });
    maxV = 0; allSeries.forEach(s=> s.pts.forEach(p=> maxV = Math.max(maxV, p.value)));
  }
  maxV = maxV * 1.12 || 1;

  const x = i => PADL + (ms.length===1 ? iw/2 : (i/(ms.length-1))*iw);
  const y = v => PADT + ih - (v/maxV)*ih;

  let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Monthly revenue trend">`;
  for(let g=0; g<=4; g++){
    const v = maxV*(g/4), yy = y(v);
    s += `<line class="grid-l" x1="${PADL}" y1="${yy}" x2="${W-PADR}" y2="${yy}"/>`;
    s += `<text class="lbl" x="${PADL-8}" y="${yy+3.5}" text-anchor="end">${fmtMoneyShort(v)}</text>`;
  }
  s += `<line class="ax" x1="${PADL}" y1="${PADT+ih}" x2="${W-PADR}" y2="${PADT+ih}"/>`;

  ms.forEach((m,i)=>{
    if(i % 6 === 0 || i === ms.length-1){
      const yr = m.slice(0,4), mo = m.slice(5);
      const lab = (mo==="01" || i===0) ? yr : mo;
      s += `<text class="lbl" x="${x(i)}" y="${H-14}" text-anchor="middle">${lab}</text>`;
    }
  });

  allSeries.forEach(ser=>{
    const col = CAT_COLOR[ser.cat];
    const path = ser.pts.map((p,i)=> (i?"L":"M") + x(i).toFixed(1) + " " + y(p.value).toFixed(1)).join(" ");
    s += `<path d="${path}" fill="none" stroke="${col}" stroke-width="2.1" stroke-linejoin="round"/>`;
    ser.pts.forEach((p,i)=>{
      s += `<circle cx="${x(i).toFixed(1)}" cy="${y(p.value).toFixed(1)}" r="7" fill="transparent"
            data-tip="${p.month} &middot; ${ser.cat}<br><b>${fmtMoney(p.value)}</b>"/>`;
    });
  });
  s += `</svg>`;
  host.innerHTML = s;
  bindTips(host);

  document.getElementById("trend-legend").innerHTML = catList.map(c=>
    `<span><i style="background:${CAT_COLOR[c]}"></i>${c}</span>`).join("");
}

document.querySelectorAll("[data-cat]").forEach(b=>{
  b.addEventListener("click", ()=>{
    document.querySelectorAll("[data-cat]").forEach(x=>x.classList.remove("on"));
    b.classList.add("on"); TREND_CAT = b.dataset.cat; drawTrend();
  });
});
document.querySelectorAll("[data-metric]").forEach(b=>{
  b.addEventListener("click", ()=>{
    document.querySelectorAll("[data-metric]").forEach(x=>x.classList.remove("on"));
    b.classList.add("on"); TREND_METRIC = b.dataset.metric; drawTrend();
  });
});
drawTrend();

/* ---------- category bars ---------- */
(function(){
  const rows = D.byCategory.slice().sort((a,b)=> b.Revenue - a.Revenue);
  const host = document.getElementById("catChart");
  const W = 540, H = 250, PADL = 56, PADR = 10, PADT = 10, PADB = 46;
  const iw = W-PADL-PADR, ih = H-PADT-PADB;
  const maxV = Math.max(...rows.map(r=>Math.max(r.Revenue, r.Profit))) * 1.1;
  const bw = iw / rows.length;

  let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Revenue vs profit by category">`;
  for(let g=0; g<=4; g++){
    const v = maxV*(g/4), yy = PADT+ih-(v/maxV)*ih;
    s += `<line class="grid-l" x1="${PADL}" y1="${yy}" x2="${W-PADR}" y2="${yy}"/>`;
    s += `<text class="lbl" x="${PADL-7}" y="${yy+3.5}" text-anchor="end">${fmtMoneyShort(v)}</text>`;
  }
  rows.forEach((r,i)=>{
    const gx = PADL + i*bw;
    const w = bw*0.26;
    const pairs = [
      {v:r.Revenue, x:gx + bw*0.20, c:"#2e6da4", lab:"Revenue"},
      {v:r.Profit,  x:gx + bw*0.52, c:"#3f9c8f", lab:"Profit"}
    ];
    pairs.forEach(p=>{
      const h = Math.max(1, (p.v/maxV)*ih);
      s += `<rect class="bar" x="${p.x}" y="${PADT+ih-h}" width="${w}" height="${h}" fill="${p.c}" rx="2"
            data-tip="${r["Product Category"]}<br>${p.lab}: <b>${fmtMoney(p.v)}</b><br>Margin: ${r.Margin_Pct}%"/>`;
    });
    const name = r["Product Category"];
    const short = name === "Office Supplies" ? "Office Supplies" : name;
    s += `<text class="lbl-b" x="${gx+bw/2}" y="${H-26}" text-anchor="middle">${short}</text>`;
    s += `<text class="lbl" x="${gx+bw/2}" y="${H-13}" text-anchor="middle">${r.Margin_Pct}% margin</text>`;
  });
  s += `<line class="ax" x1="${PADL}" y1="${PADT+ih}" x2="${W-PADR}" y2="${PADT+ih}"/></svg>`;
  host.innerHTML = s; bindTips(host);
})();

/* ---------- discount chart (reliable bands only) ---------- */
(function(){
  const rows = D.discount.filter(r=> r.Lines >= 100);
  const host = document.getElementById("discChart");
  const W = 540, H = 250, PADL = 48, PADR = 10, PADT = 12, PADB = 46;
  const iw = W-PADL-PADR, ih = H-PADT-PADB;
  const maxV = Math.max(...rows.map(r=>Math.max(r.Margin_Pct, r.Loss_Line_Share))) * 1.18;
  const bw = iw / rows.length;

  let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Margin by discount band">`;
  for(let g=0; g<=4; g++){
    const v = maxV*(g/4), yy = PADT+ih-(v/maxV)*ih;
    s += `<line class="grid-l" x1="${PADL}" y1="${yy}" x2="${W-PADR}" y2="${yy}"/>`;
    s += `<text class="lbl" x="${PADL-7}" y="${yy+3.5}" text-anchor="end">${v.toFixed(0)}%</text>`;
  }
  rows.forEach((r,i)=>{
    const gx = PADL + i*bw;
    const w = bw*0.26;
    const pairs = [
      {v:r.Margin_Pct, x:gx+bw*0.20, c:"#1e8449", lab:"Margin %"},
      {v:r.Loss_Line_Share, x:gx+bw*0.52, c:"#c0392b", lab:"Loss-making lines %"}
    ];
    pairs.forEach(p=>{
      const h = Math.max(1,(p.v/maxV)*ih);
      s += `<rect class="bar" x="${p.x}" y="${PADT+ih-h}" width="${w}" height="${h}" fill="${p.c}" rx="2"
            data-tip="Discount ${r["Discount Band"]}<br>${p.lab}: <b>${p.v.toFixed(1)}%</b><br>n = ${r.Lines.toLocaleString()} lines"/>`;
    });
    s += `<text class="lbl-b" x="${gx+bw/2}" y="${H-26}" text-anchor="middle">${r["Discount Band"]}</text>`;
    s += `<text class="lbl" x="${gx+bw/2}" y="${H-13}" text-anchor="middle">n=${r.Lines.toLocaleString()}</text>`;
  });
  s += `<line class="ax" x1="${PADL}" y1="${PADT+ih}" x2="${W-PADR}" y2="${PADT+ih}"/></svg>`;
  host.innerHTML = s; bindTips(host);
})();

/* ---------- discount table ---------- */
(function(){
  const rows = D.discount;
  let h = `<table><thead><tr><th>Discount band</th><th class="num">Order lines</th>
    <th class="num">Revenue</th><th class="num">Profit</th><th class="num">Margin %</th>
    <th class="num">Loss-making lines</th><th>Reliable?</th></tr></thead><tbody>`;
  rows.forEach(r=>{
    const ok = r.Lines >= 100;
    h += `<tr><td><b>${r["Discount Band"]}</b></td>
      <td class="num">${r.Lines.toLocaleString()}</td>
      <td class="num">${fmtMoney(r.Revenue)}</td>
      <td class="num" style="color:${r.Profit<0?'var(--red)':'inherit'}">${fmtMoney(r.Profit)}</td>
      <td class="num" style="font-weight:600;color:${r.Margin_Pct<10?'var(--red)':'var(--green)'}">${r.Margin_Pct.toFixed(1)}%</td>
      <td class="num">${r.Loss_Line_Share.toFixed(1)}%</td>
      <td class="flag ${ok?'':'bad'}">${ok?'Yes':'Too few rows'}</td></tr>`;
  });
  h += `</tbody></table>`;
  document.getElementById("discTable").innerHTML = h;
})();

/* ---------- region x segment heatmap ---------- */
(function(){
  const regions = [...new Set(D.regionSegment.map(r=>r.Region))].sort();
  const segs = [...new Set(D.regionSegment.map(r=>r["Customer Segment"]))].sort();
  const get = (reg,seg) => {
    const f = D.regionSegment.find(r=>r.Region===reg && r["Customer Segment"]===seg);
    return f ? f.Sales : 0;
  };
  const maxV = Math.max(...D.regionSegment.map(r=>r.Sales));
  let h = `<table><thead><tr><th>Region</th>${segs.map(s=>`<th class="num">${s}</th>`).join("")}</tr></thead><tbody>`;
  regions.forEach(reg=>{
    h += `<tr><td><b>${reg}</b></td>`;
    segs.forEach(seg=>{
      const v = get(reg,seg);
      const a = 0.08 + (v/maxV)*0.72;
      h += `<td class="num" style="background:rgba(46,109,164,${a.toFixed(2)});
            color:${a>0.5?'#fff':'var(--txt)'}">${fmtMoneyShort(v)}</td>`;
    });
    h += `</tr>`;
  });
  h += `</tbody></table>`;
  document.getElementById("heat").innerHTML = h;
})();

/* ---------- shipping ---------- */
(function(){
  const rows = D.shipping.slice().sort((a,b)=> a.Avg_Shipping_Cost - b.Avg_Shipping_Cost);
  const host = document.getElementById("shipChart");
  const W = 540, H = 190, PADL = 100, PADR = 40, PADT = 10, PADB = 22;
  const iw = W-PADL-PADR, ih = H-PADT-PADB;
  const maxV = Math.max(...rows.map(r=>r.Avg_Shipping_Cost)) * 1.08;
  const bh = ih / rows.length;

  let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Average shipping cost by mode">`;
  rows.forEach((r,i)=>{
    const y = PADT + i*bh + bh*0.18;
    const h = bh*0.64;
    const w = (r.Avg_Shipping_Cost/maxV)*iw;
    const col = r["Ship Mode"]==="Delivery Truck" ? "#c0392b" : "#2e6da4";
    s += `<rect class="bar" x="${PADL}" y="${y}" width="${w}" height="${h}" fill="${col}" rx="2"
          data-tip="${r["Ship Mode"]}<br>Avg cost: <b>$${r.Avg_Shipping_Cost.toFixed(2)}</b><br>
          Avg delivery: ${r.Avg_Ship_Days.toFixed(2)} days<br>${Math.round(r.Shipments).toLocaleString()} shipments"/>`;
    s += `<text class="lbl-b" x="${PADL-8}" y="${y+h/2+4}" text-anchor="end">${r["Ship Mode"]}</text>`;
    s += `<text class="lbl" x="${PADL+w+7}" y="${y+h/2+4}">$${r.Avg_Shipping_Cost.toFixed(2)}</text>`;
  });
  s += `</svg>`;
  host.innerHTML = s; bindTips(host);

  let h = `<table style="margin-top:6px"><thead><tr><th>Ship mode</th><th class="num">Shipments</th>
    <th class="num">Avg days</th><th class="num">Avg cost</th></tr></thead><tbody>`;
  D.shipping.slice().sort((a,b)=>a.Avg_Ship_Days-b.Avg_Ship_Days).forEach(r=>{
    h += `<tr><td>${r["Ship Mode"]}</td>
      <td class="num">${Math.round(r.Shipments).toLocaleString()}</td>
      <td class="num">${r.Avg_Ship_Days.toFixed(2)}</td>
      <td class="num">$${r.Avg_Shipping_Cost.toFixed(2)}</td></tr>`;
  });
  h += `</tbody></table>`;
  document.getElementById("shipTable").innerHTML = h;
})();
</script>
</body>
</html>
"""

out = os.path.join(HERE, "dashboard", "index.html")
html = HTML.replace("__DATA__", DATA_JSON)
with open(out, "w") as f:
    f.write(html)
print("saved", out, f"({len(html)/1024:.0f} KB)")
