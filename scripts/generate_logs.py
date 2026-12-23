"""Step 1: write three hours of fake payments, with two incidents hidden inside."""
import csv
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
from simulator import make_transaction  # noqa: E402

START = datetime(2026, 12, 23, 9, 0)
MINUTES = 180
PAYMENTS_PER_MINUTE = 40
SEED = 42  # same seed = same data every time

# (first minute, last minute, incident). Change these to invent your own.
SCHEDULE = [(50, 65, "bank_outage"), (125, 133, "gateway_timeout")]


def main():
    rng = random.Random(SEED)
    rows = []
    for minute in range(MINUTES):
        incident = next((kind for a, b, kind in SCHEDULE if a <= minute < b), None)
        for second in sorted(rng.uniform(0, 59.9) for _ in range(PAYMENTS_PER_MINUTE)):
            rows.append(make_transaction(rng, START + timedelta(minutes=minute, seconds=second), incident))

    out = ROOT / "data" / "transactions.csv"
    out.parent.mkdir(exist_ok=True)
    with out.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} fake payments to {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
