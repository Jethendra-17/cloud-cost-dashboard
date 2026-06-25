"""
Analytics engine.
Parses the named SQL query library, runs each query against the billing DB,
computes KPIs and actionable insights, and exports JSON for the dashboard.
"""
import json
import re
import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DB = BASE / "data" / "billing.db"
SQL_FILE = BASE / "sql" / "queries.sql"
OUT = BASE / "dashboard" / "data.json"


def load_named_queries(path):
    """Parse `-- name: x` annotated statements out of the SQL file."""
    text = path.read_text()
    queries = {}
    blocks = re.split(r"-- name:\s*(\w+)", text)
    # blocks[0] is preamble; then alternating name, body
    for i in range(1, len(blocks), 2):
        name = blocks[i].strip()
        body = blocks[i + 1]
        # remove inline/full-line SQL comments first so a ';' inside a
        # comment can't truncate the statement
        body = re.sub(r"--[^\n]*", "", body)
        # keep everything up to the statement terminator ';'
        body = body.split(";")[0].strip()
        lines = [ln for ln in body.splitlines() if ln.strip()]
        queries[name] = "\n".join(lines)
    return queries


def run(conn, sql):
    cur = conn.cursor()
    cur.execute(sql)
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, row)) for row in cur.fetchall()]


def build_insights(results):
    """Turn raw query output into plain-language, actionable insights."""
    insights = []

    svc = results["spend_by_service"]
    top_svc = svc[0]
    insights.append(
        f"{top_svc['service']} is the single largest cost driver at "
        f"${top_svc['net_cost']:,.0f} ({top_svc['pct_of_total']}% of total spend). "
        f"Prioritize rightsizing or committed-use discounts here for the biggest impact."
    )

    proj = results["spend_by_project"]
    top_proj = proj[0]
    insights.append(
        f"Project '{top_proj['project_id']}' ({top_proj['team']} team) accounts for "
        f"${top_proj['net_cost']:,.0f} — the highest of any project. "
        f"Recommend a cost review with the {top_proj['team']} team."
    )

    anomalies = results["anomalies"]
    if anomalies:
        days = ", ".join(a["usage_date"] for a in anomalies)
        insights.append(
            f"Detected {len(anomalies)} spend anomaly day(s) exceeding 2σ above the mean: {days}. "
            f"Investigate these for runaway jobs or misconfigured resources."
        )
    else:
        insights.append("No spend anomalies detected above the 2σ threshold — spend is stable.")

    credits = results["credits_by_service"]
    total_credits = sum(c["credits"] for c in credits)
    insights.append(
        f"${abs(total_credits):,.0f} in credits/discounts were captured across all services. "
        f"Verify all eligible workloads are enrolled in sustained-use and committed-use discounts."
    )

    trend = results["spend_moving_avg"]
    if len(trend) >= 14:
        first = trend[6]["moving_avg_7d"]   # first valid 7d avg
        last = trend[-1]["moving_avg_7d"]
        if first:
            growth = 100.0 * (last - first) / first
            direction = "increased" if growth >= 0 else "decreased"
            insights.append(
                f"7-day average daily spend has {direction} {abs(growth):.0f}% over the period "
                f"(${first:,.0f} → ${last:,.0f}). "
                + ("Trending up — set a budget alert." if growth >= 0 else "Cost optimization is working.")
            )

    return insights


def compute_kpis(results):
    daily = results["daily_spend"]
    total = sum(d["net_cost"] for d in daily)
    avg_daily = total / len(daily) if daily else 0
    return {
        "total_spend": round(total, 2),
        "avg_daily_spend": round(avg_daily, 2),
        "projected_monthly": round(avg_daily * 30, 2),
        "num_days": len(daily),
        "num_services": len(results["spend_by_service"]),
        "num_projects": len(results["spend_by_project"]),
        "anomaly_count": len(results["anomalies"]),
    }


def main():
    queries = load_named_queries(SQL_FILE)
    conn = sqlite3.connect(DB)
    conn.create_function("SQRT", 1, lambda x: x ** 0.5 if x and x > 0 else 0)

    results = {name: run(conn, sql) for name, sql in queries.items()}
    conn.close()

    payload = {
        "kpis": compute_kpis(results),
        "insights": build_insights(results),
        "daily_spend": results["daily_spend"],
        "spend_by_service": results["spend_by_service"],
        "spend_by_project": results["spend_by_project"],
        "top_skus": results["top_skus"],
        "spend_moving_avg": results["spend_moving_avg"],
        "anomalies": results["anomalies"],
        "spend_by_region": results["spend_by_region"],
        "credits_by_service": results["credits_by_service"],
    }

    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2))
    print(f"Analytics complete -> {OUT}")
    print(f"\nKPIs: {json.dumps(payload['kpis'], indent=2)}")
    print("\nInsights:")
    for i in payload["insights"]:
        print(f"  • {i}")


if __name__ == "__main__":
    main()
