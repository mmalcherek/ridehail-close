import csv
from pathlib import Path

from ridehail import db

# nazwa widoku -> (kolumny w kolejności, ORDER BY z README)
REPORTS = {
    "daily_city_revenue": (
        ["business_date", "city", "completed_trips", "revenue_pln"],
        "business_date, city",
    ),
    "driver_payouts": (
        ["business_date", "driver_id", "completed_trips", "gross_pln", "payout_pln"],
        "business_date, driver_id",
    ),
    "driver_leaderboard": (
        ["business_date", "city", "driver_id", "payout_pln", "rank_in_city"],
        "business_date, city, rank_in_city, driver_id",
    ),
}


def write_reports(reports_dir: Path) -> None:
    reports_dir.mkdir(parents=True, exist_ok=True)
    for name, (columns, order_by) in REPORTS.items():
        rows = db.fetch_all(
            f"SELECT {', '.join(columns)} FROM mart.{name} ORDER BY {order_by}"
        )
        with (reports_dir / f"{name}.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(columns)
            for row in rows:
                writer.writerow([row[c] for c in columns])