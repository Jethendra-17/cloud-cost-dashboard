# Cloud Cost & Data Analytics Dashboard

An analytics dashboard that takes cloud billing data, analyzes it with SQL, and visualizes where the money is going — so cloud spend is easy to understand and control.

**Built with:** Python · SQL · GCP (Google Cloud billing schema)

---

## The problem

Cloud bills get big and confusing fast. A company can spend tens of thousands a month across dozens of services and have no clear picture of *where* the money goes or *why* costs suddenly jump. This project turns raw billing data into a clear dashboard with actionable insights.

---

## What it does

The project runs as a 3-stage pipeline:

1. **Generate data** — Creates realistic cloud billing data in the same format Google Cloud's billing export uses (project, service, region, usage, and cost).
2. **Analyze with SQL** — Runs SQL queries to break spending down by service, project, and region, track spending trends, and automatically flag unusual cost spikes.
3. **Visualize** — Builds an interactive dashboard showing key metrics, charts, and plain-language recommendations.

---

## Key features

- **Spend breakdowns** by service, project/team, and region
- **Trend tracking** with a 7-day moving average to smooth out daily noise
- **Anomaly detection** that flags any day where spending was unusually high (more than 2 standard deviations above average) — useful for catching runaway jobs early
- **Automated insights** that translate the numbers into recommendations, e.g. *"Compute Engine is 51% of total spend — review committed-use discounts here."*
- **Interactive dashboard** with KPIs and charts, viewable in any web browser

---

## How to run it

You only need Python installed — the project uses Python's built-in libraries, so there's nothing extra to install.

```bash
# 1. Generate the billing data
python scripts/generate_data.py

# 2. Run the SQL analytics and generate insights
python scripts/analytics.py

# 3. Build the dashboard
python scripts/build_dashboard.py
```

Then open `dashboard/index.html` in your web browser to view the dashboard.

---

## Project structure

```
cloud-cost-dashboard/
├── sql/
│   └── queries.sql          # SQL query library (spend analysis + anomaly detection)
├── scripts/
│   ├── generate_data.py     # creates the sample billing data
│   ├── analytics.py         # runs the SQL and computes insights
│   └── build_dashboard.py   # builds the dashboard
├── data/                    # generated billing data (CSV + database)
└── dashboard/
    └── index.html           # the interactive dashboard
```

---

## How it connects to real Google Cloud

The SQL queries are written to work with Google Cloud's real billing export in BigQuery with only minor changes — pointing them at the real billing table instead of the local sample database. This keeps the project realistic and production-relevant.

---

## What I learned

- Writing SQL with window functions (moving averages) and statistical anomaly detection
- Structuring a data pipeline from raw data to analysis to visualization
- Translating raw numbers into clear, actionable business insights
