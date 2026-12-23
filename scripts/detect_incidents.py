"""Step 2: read the payments, find incidents, write a report and a chart."""
import csv
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent

# ---- YOUR DECISIONS: what counts as an incident? ----
ALERT_THRESHOLD = 0.10     # open an incident at 10% technical errors
CRITICAL_THRESHOLD = 0.30  # call it critical at 30%
WINDOW_MINUTES = 3         # average over 3 minutes, so one bad minute is not an alarm
ONE_BANK_SHARE = 0.80      # blame one bank if it has 80% of the errors
# -----------------------------------------------------


def load(path):
    """Group payments by minute."""
    minutes = defaultdict(list)
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            when = datetime.fromisoformat(row["timestamp"]).replace(second=0)
            minutes[when].append(row)
    return dict(sorted(minutes.items()))


def error_rates(minutes):
    """Error rate for each minute, averaged over the last WINDOW_MINUTES."""
    rates = {}
    for now in minutes:
        window = [tx for back in range(WINDOW_MINUTES)
                  for tx in minutes.get(now - timedelta(minutes=back), [])]
        rates[now] = sum(tx["status"] == "error" for tx in window) / len(window)
    return rates


def find_incidents(minutes, rates):
    """An incident is an unbroken run of minutes at or above the threshold."""
    runs, run = [], []
    for now, rate in rates.items():
        if rate >= ALERT_THRESHOLD:
            run.append(now)
        elif run:
            runs.append(run)
            run = []
    if run:
        runs.append(run)
    return [describe(run, minutes, rates) for run in runs]


def describe(run, minutes, rates):
    errors = [tx for now in run for tx in minutes[now] if tx["status"] == "error"]
    peak = max(rates[now] for now in run)
    bank, bank_errors = Counter(tx["bank"] for tx in errors).most_common(1)[0]
    reason = Counter(tx["reason"] for tx in errors).most_common(1)[0][0]
    one_bank = bank_errors / len(errors) >= ONE_BANK_SHARE
    return {
        "start": run[0],
        "end": run[-1] + timedelta(minutes=1),
        "peak": peak,
        "severity": "CRITICAL" if peak >= CRITICAL_THRESHOLD else "WARNING",
        "failed": len(errors),
        "amount": sum(float(tx["amount_pln"]) for tx in errors),
        "affected": bank if one_bank else "All banks",
        "reason": reason,
        "first_check": (f"Contact {bank} and check their status page" if one_bank
                        else "Check our payment gateway: response times, recent changes, network"),
    }


def write_report(incidents, path):
    lines = ["# Incident report", "", f"Incidents found: {len(incidents)}", ""]
    for number, i in enumerate(incidents, 1):
        length = int((i["end"] - i["start"]).total_seconds() // 60)
        lines += [
            f"## Incident {number}: {i['severity']}", "",
            f"- Alert open: {i['start']:%H:%M} to {i['end']:%H:%M} ({length} min)",
            f"- Peak error rate: {i['peak']:.0%}",
            f"- Affected: {i['affected']}",
            f"- Main error: {i['reason']}",
            f"- Failed payments: {i['failed']} (PLN {i['amount']:,.2f})",
            f"- Check first: {i['first_check']}", "",
        ]
    path.write_text("\n".join(lines))
    print("\n".join(lines))


def draw_chart(rates, incidents, path):
    blue, red, ink, muted = "#257de0", "#dc3c3d", "#0b0b0b", "#52514e"
    fig, ax = plt.subplots(figsize=(11, 5.2), facecolor="#ffffff")
    ax.set_facecolor("#ffffff")
    times, values = list(rates), [rate * 100 for rate in rates.values()]
    top = max(max(values) * 1.35, ALERT_THRESHOLD * 200)

    ax.plot(times, values, color=blue, linewidth=2)
    ax.axhline(ALERT_THRESHOLD * 100, color=muted, linewidth=1, linestyle=(0, (4, 3)))
    ax.text(times[0], ALERT_THRESHOLD * 100 + top * 0.015,
            f"Alert threshold {ALERT_THRESHOLD:.0%}", color=muted, fontsize=10)
    for i in incidents:
        inside = [t for t in times if i["start"] <= t < i["end"]]
        ax.plot(inside, [rates[t] * 100 for t in inside], color=red, linewidth=2.5)
        ax.axvspan(i["start"], i["end"], color=red, alpha=0.08, linewidth=0)
        middle = i["start"] + (i["end"] - i["start"]) / 2
        ax.text(middle, i["peak"] * 100 + top * 0.03,
                f"{i['severity'].title()}: {i['affected']}\npeak {i['peak']:.0%}",
                ha="center", va="bottom", color=ink, fontsize=10)

    ax.set_title("Payment error rate, with incidents in red", loc="left",
                 color=ink, fontsize=15, fontweight="bold", pad=26)
    ax.text(0, 1.03, f"Technical errors, {WINDOW_MINUTES}-minute average. Simulated data.",
            transform=ax.transAxes, color=muted, fontsize=10)
    ax.set_ylim(0, top)
    ax.set_xlim(times[0], times[-1])
    ax.yaxis.set_major_formatter(lambda value, _: f"{value:.0f}%")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    ax.grid(axis="y", color="#e1e0d9", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(colors=muted, length=0)
    fig.tight_layout()
    fig.savefig(path, dpi=180)


def main():
    source = ROOT / "data" / "transactions.csv"
    if not source.exists():
        raise SystemExit("No data yet. Run first: python scripts/generate_logs.py")
    minutes = load(source)
    rates = error_rates(minutes)
    incidents = find_incidents(minutes, rates)
    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    write_report(incidents, reports / "incident_report.md")
    draw_chart(rates, incidents, reports / "error_rate.png")
    print("Saved reports/incident_report.md and reports/error_rate.png")


if __name__ == "__main__":
    main()
