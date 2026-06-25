# Cloud Cost & Data Analytics Dashboard

**Stack:** Python · SQL · GCP (BigQuery-compatible schema)

An end-to-end analytics dashboard that visualizes cloud usage and cost data. It
ingests GCP-style billing exports, runs a library of SQL queries to surface
cost drivers, anomalies, and savings opportunities, and renders the results in
an interactive dashboard.

## What it does

- **Ingests** a GCP billing-export dataset (BigQuery export schema: project,
  service, SKU, region, usage, cost, credits, net cost).
- **Processes** the data with a parameterized SQL query library covering daily
  spend trends, per-service/project/region breakdowns, top SKUs, 7-day moving
  averages, credit capture, and 2σ cost-anomaly detection.
- **Surfaces insights** automatically: largest cost driver, most expensive
  project, spend anomalies, discount capture, and trend direction — each phrased
  as an actionable recommendation.
- **Visualizes** everything in a standalone, dependency-light HTML dashboard
  (KPIs, trend lines, service/project/region charts, SKU table, insights).

## Project structure

```
cloud-cost-dashboard/
├── sql/
│   └── queries.sql          # named, BigQuery-portable SQL query library
├── scripts/
│   ├── generate_data.py     # builds realistic billing data -> CSV + SQLite
│   ├── analytics.py         # runs SQL, computes KPIs + insights -> data.json
│   └── build_dashboard.py   # embeds results into a standalone dashboard
├── data/
│   ├── billing_export.csv   # raw billing export
│   └── billing.db           # SQLite analytics DB
└── dashboard/
    ├── data.json            # computed metrics + insights
    └── index.html           # interactive dashboard
```

## Run it

```bash
python scripts/generate_data.py     # 1. generate the dataset
python scripts/analytics.py         # 2. run SQL analytics + insights
python scripts/build_dashboard.py   # 3. build the dashboard
# open dashboard/index.html
```

## Porting to real GCP

The SQL is written to port cleanly to BigQuery. Point the queries at your
billing export table (`project.dataset.gcp_billing_export_v1_XXXXXX`), map
`net_cost` → `cost + SUM(credits.amount)`, and swap the SQLite runner in
`analytics.py` for the `google-cloud-bigquery` client. The dashboard layer is
unchanged.

## Key techniques demonstrated

- BigQuery-compatible SQL: CTEs, window functions (moving averages), aggregate
  share-of-total, and statistical anomaly detection.
- A lightweight named-query loader so SQL lives in `.sql` files, not in strings.
- Automated narrative insight generation from query output.
- Zero-dependency dashboard (Chart.js via CDN) for easy sharing.
