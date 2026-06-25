"""
Generate realistic GCP-style billing export data.
Mimics the BigQuery billing export schema GCP produces.
"""
import csv
import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

random.seed(42)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATA_DIR.mkdir(exist_ok=True)

PROJECTS = [
    ("prod-web-platform", "Engineering"),
    ("data-pipeline-prod", "Data"),
    ("ml-training", "Data Science"),
    ("staging-env", "Engineering"),
    ("analytics-warehouse", "Data"),
    ("internal-tools", "Operations"),
]

# service -> list of (sku, base_daily_cost, unit)
SERVICES = {
    "Compute Engine": [
        ("N2 Instance Core running", 12.0, "hour"),
        ("N2 Instance Ram running", 4.5, "gibibyte hour"),
        ("Storage PD Capacity", 2.0, "gibibyte month"),
    ],
    "BigQuery": [
        ("Analysis Slots", 8.0, "slot hour"),
        ("Active Storage", 1.2, "gibibyte month"),
        ("Streaming Insert", 0.6, "gibibyte"),
    ],
    "Cloud Storage": [
        ("Standard Storage US", 1.5, "gibibyte month"),
        ("Class A Operations", 0.4, "operation"),
        ("Network Egress", 3.0, "gibibyte"),
    ],
    "Cloud SQL": [
        ("DB Standard Core", 6.0, "hour"),
        ("DB Standard RAM", 2.5, "gibibyte hour"),
        ("DB Storage SSD", 1.0, "gibibyte month"),
    ],
    "Kubernetes Engine": [
        ("Cluster Management Fee", 2.4, "hour"),
        ("Autopilot Pod vCPU", 5.0, "hour"),
    ],
    "Cloud Functions": [
        ("CPU Time", 0.8, "ghz second"),
        ("Invocations", 0.2, "invocation"),
    ],
}

REGIONS = ["us-central1", "us-east1", "europe-west1", "asia-south1"]


def generate(days=90):
    rows = []
    start = datetime.now().date() - timedelta(days=days)
    row_id = 0

    for d in range(days):
        day = start + timedelta(days=d)
        # weekly seasonality: weekends cheaper for some workloads
        weekend = day.weekday() >= 5
        # gradual cost growth trend over the period
        trend = 1.0 + (d / days) * 0.35

        for project, team in PROJECTS:
            # each project uses a subset of services
            n_services = random.randint(3, len(SERVICES))
            project_services = random.sample(list(SERVICES.items()), n_services)

            for service, skus in project_services:
                region = random.choice(REGIONS)
                for sku, base, unit in skus:
                    if random.random() < 0.15:
                        continue  # not every sku every day

                    factor = trend
                    if weekend and service in ("Compute Engine", "Kubernetes Engine"):
                        factor *= 0.6
                    if service == "ML training" or project == "ml-training":
                        factor *= random.uniform(0.5, 2.5)  # spiky

                    noise = random.uniform(0.7, 1.3)
                    usage = round(base * factor * noise * random.uniform(5, 40), 4)
                    unit_price = round(base / random.uniform(8, 15), 6)
                    cost = round(usage * unit_price, 4)
                    # occasional credits (sustained use discounts)
                    credit = -round(cost * random.uniform(0.05, 0.2), 4) if random.random() < 0.3 else 0.0

                    rows.append({
                        "id": row_id,
                        "usage_date": day.isoformat(),
                        "project_id": project,
                        "team": team,
                        "service": service,
                        "sku": sku,
                        "region": region,
                        "usage_amount": usage,
                        "usage_unit": unit,
                        "cost": cost,
                        "credits": credit,
                        "net_cost": round(cost + credit, 4),
                        "currency": "USD",
                    })
                    row_id += 1

    return rows


def write_csv(rows):
    path = DATA_DIR / "billing_export.csv"
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows):,} rows -> {path}")
    return path


def build_sqlite(rows):
    """Build a SQLite DB so SQL queries run with zero external dependencies."""
    db_path = DATA_DIR / "billing.db"
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE billing (
            id INTEGER PRIMARY KEY,
            usage_date TEXT,
            project_id TEXT,
            team TEXT,
            service TEXT,
            sku TEXT,
            region TEXT,
            usage_amount REAL,
            usage_unit TEXT,
            cost REAL,
            credits REAL,
            net_cost REAL,
            currency TEXT
        )
    """)
    cur.executemany("""
        INSERT INTO billing VALUES
        (:id,:usage_date,:project_id,:team,:service,:sku,:region,
         :usage_amount,:usage_unit,:cost,:credits,:net_cost,:currency)
    """, rows)
    cur.execute("CREATE INDEX idx_date ON billing(usage_date)")
    cur.execute("CREATE INDEX idx_project ON billing(project_id)")
    cur.execute("CREATE INDEX idx_service ON billing(service)")
    conn.commit()
    conn.close()
    print(f"Built SQLite DB -> {db_path}")
    return db_path


if __name__ == "__main__":
    rows = generate(days=90)
    write_csv(rows)
    build_sqlite(rows)
    total = sum(r["net_cost"] for r in rows)
    print(f"Total net cost across period: ${total:,.2f}")
