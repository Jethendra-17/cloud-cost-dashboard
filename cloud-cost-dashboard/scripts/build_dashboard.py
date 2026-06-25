"""Build a standalone HTML dashboard with data embedded inline."""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = json.load(open(BASE / "dashboard" / "data.json"))
OUT = BASE / "dashboard" / "index.html"

HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cloud Cost &amp; Data Analytics Dashboard</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
<style>
  :root{
    --bg:#0d1117; --panel:#161b22; --panel2:#1c2330; --border:#30363d;
    --txt:#e6edf3; --muted:#8b949e; --accent:#58a6ff; --green:#3fb950;
    --red:#f85149; --amber:#d29922; --purple:#bc8cff;
  }
  *{box-sizing:border-box;margin:0;padding:0}
  body{background:var(--bg);color:var(--txt);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;padding:28px;line-height:1.5}
  h1{font-size:24px;font-weight:650;letter-spacing:-.3px}
  .sub{color:var(--muted);font-size:13px;margin-top:4px;margin-bottom:24px}
  .grid{display:grid;gap:16px}
  .kpis{grid-template-columns:repeat(auto-fit,minmax(180px,1fr));margin-bottom:20px}
  .card{background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:18px}
  .kpi .label{color:var(--muted);font-size:12px;text-transform:uppercase;letter-spacing:.6px}
  .kpi .value{font-size:26px;font-weight:680;margin-top:6px}
  .kpi .value.small{font-size:20px}
  .charts{grid-template-columns:2fr 1fr}
  .charts2{grid-template-columns:1fr 1fr;margin-top:16px}
  .card h3{font-size:14px;font-weight:600;margin-bottom:14px;color:var(--txt)}
  .chart-wrap{position:relative;height:280px}
  .chart-wrap.tall{height:320px}
  .insights{margin-top:20px}
  .insight{display:flex;gap:12px;padding:12px 0;border-bottom:1px solid var(--border);font-size:14px}
  .insight:last-child{border-bottom:none}
  .dot{flex:none;width:8px;height:8px;border-radius:50%;margin-top:7px;background:var(--accent)}
  table{width:100%;border-collapse:collapse;font-size:13px}
  th{text-align:left;color:var(--muted);font-weight:500;padding:8px 10px;border-bottom:1px solid var(--border);font-size:11px;text-transform:uppercase;letter-spacing:.5px}
  td{padding:9px 10px;border-bottom:1px solid var(--panel2)}
  tr:last-child td{border-bottom:none}
  .num{text-align:right;font-variant-numeric:tabular-nums}
  .tag{font-size:11px;padding:2px 8px;border-radius:20px;background:var(--panel2);color:var(--muted)}
  @media(max-width:900px){.charts,.charts2{grid-template-columns:1fr}}
</style>
</head>
<body>
  <h1>Cloud Cost &amp; Data Analytics Dashboard</h1>
  <div class="sub">GCP billing analytics &middot; __DAYS__-day window &middot; Python &middot; SQL &middot; GCP</div>

  <div class="grid kpis" id="kpis"></div>

  <div class="grid charts">
    <div class="card">
      <h3>Daily Spend &amp; 7-Day Moving Average</h3>
      <div class="chart-wrap tall"><canvas id="trendChart"></canvas></div>
    </div>
    <div class="card">
      <h3>Spend by Service</h3>
      <div class="chart-wrap tall"><canvas id="serviceChart"></canvas></div>
    </div>
  </div>

  <div class="grid charts2">
    <div class="card">
      <h3>Spend by Project</h3>
      <div class="chart-wrap"><canvas id="projectChart"></canvas></div>
    </div>
    <div class="card">
      <h3>Spend by Region</h3>
      <div class="chart-wrap"><canvas id="regionChart"></canvas></div>
    </div>
  </div>

  <div class="grid charts2">
    <div class="card">
      <h3>Top 10 SKUs by Cost</h3>
      <table id="skuTable"><thead><tr><th>Service</th><th>SKU</th><th class="num">Net Cost</th></tr></thead><tbody></tbody></table>
    </div>
    <div class="card">
      <h3>Actionable Insights</h3>
      <div class="insights" id="insights"></div>
    </div>
  </div>

<script>
const D = __DATA__;
const fmt = n => '$' + Number(n).toLocaleString('en-US',{maximumFractionDigits:0});
const C = {grid:'#21262d', txt:'#8b949e'};
Chart.defaults.color = C.txt;
Chart.defaults.font.family = "-apple-system,Segoe UI,Roboto,sans-serif";

// KPIs
const k = D.kpis;
const kpis = [
  ['Total Spend', fmt(k.total_spend)],
  ['Avg Daily Spend', fmt(k.avg_daily_spend)],
  ['Projected Monthly', fmt(k.projected_monthly)],
  ['Services Tracked', k.num_services],
  ['Projects Tracked', k.num_projects],
  ['Anomalies Flagged', k.anomaly_count],
];
document.getElementById('kpis').innerHTML = kpis.map(([l,v])=>
  `<div class="card kpi"><div class="label">${l}</div><div class="value ${String(v).length>9?'small':''}">${v}</div></div>`
).join('');

// Trend
const tr = D.spend_moving_avg;
new Chart(trendChart,{type:'line',data:{labels:tr.map(d=>d.usage_date),datasets:[
  {label:'Daily',data:tr.map(d=>d.net_cost),borderColor:'#30475e',backgroundColor:'rgba(88,166,255,.08)',fill:true,pointRadius:0,borderWidth:1.5,tension:.3},
  {label:'7-Day Avg',data:tr.map(d=>d.moving_avg_7d),borderColor:'#58a6ff',pointRadius:0,borderWidth:2.5,tension:.3}
]},options:{maintainAspectRatio:false,plugins:{legend:{labels:{boxWidth:12,usePointStyle:true}}},
  scales:{x:{grid:{color:C.grid},ticks:{maxTicksLimit:8}},y:{grid:{color:C.grid},ticks:{callback:fmt}}}}});

// Service doughnut
const sv = D.spend_by_service;
const palette = ['#58a6ff','#3fb950','#d29922','#bc8cff','#f85149','#39c5cf','#db61a2'];
new Chart(serviceChart,{type:'doughnut',data:{labels:sv.map(s=>s.service),datasets:[{data:sv.map(s=>s.net_cost),backgroundColor:palette,borderColor:'#161b22',borderWidth:2}]},
  options:{maintainAspectRatio:false,cutout:'58%',plugins:{legend:{position:'bottom',labels:{boxWidth:10,padding:10,font:{size:11}}}}}});

// Project bar
const pr = D.spend_by_project;
new Chart(projectChart,{type:'bar',data:{labels:pr.map(p=>p.project_id),datasets:[{data:pr.map(p=>p.net_cost),backgroundColor:'#388bfd',borderRadius:5}]},
  options:{maintainAspectRatio:false,indexAxis:'y',plugins:{legend:{display:false}},scales:{x:{grid:{color:C.grid},ticks:{callback:fmt}},y:{grid:{display:false}}}}});

// Region bar
const rg = D.spend_by_region;
new Chart(regionChart,{type:'bar',data:{labels:rg.map(r=>r.region),datasets:[{data:rg.map(r=>r.net_cost),backgroundColor:'#3fb950',borderRadius:5}]},
  options:{maintainAspectRatio:false,plugins:{legend:{display:false}},scales:{x:{grid:{display:false}},y:{grid:{color:C.grid},ticks:{callback:fmt}}}}});

// SKU table
document.querySelector('#skuTable tbody').innerHTML = D.top_skus.map(s=>
  `<tr><td><span class="tag">${s.service}</span></td><td>${s.sku}</td><td class="num">${fmt(s.net_cost)}</td></tr>`
).join('');

// Insights
document.getElementById('insights').innerHTML = D.insights.map(i=>
  `<div class="insight"><span class="dot"></span><span>${i}</span></div>`
).join('');
</script>
</body>
</html>"""

html = HTML.replace("__DATA__", json.dumps(DATA)).replace("__DAYS__", str(DATA["kpis"]["num_days"]))
OUT.write_text(html)
print(f"Built dashboard -> {OUT} ({len(html):,} bytes)")
