"""Fake payment service: makes traffic and exposes metrics for Prometheus.

GET  /health                    is the service up?
GET  /metrics                   numbers for Prometheus
POST /incident?type=bank_outage break something on purpose
POST /incident?type=none        fix it again
"""
import json
import os
import random
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

from simulator import BANKS, INCIDENTS, make_transaction

PAYMENTS_PER_SECOND = 10
LOG_FILE = Path(os.environ.get("LOG_FILE", "logs/payments.log"))

PAYMENTS = Counter("payments_total", "Payments processed", ["bank", "status"])
DURATION = Histogram("payment_duration_seconds", "Time to process a payment",
                     buckets=[0.1, 0.25, 0.5, 1, 2, 3, 5])
INCIDENT_ACTIVE = Gauge("simulated_incident_active", "1 while an incident is simulated", ["type"])

# Create every series at zero, so the first error is counted correctly.
for bank in BANKS:
    for status in ("approved", "declined", "error"):
        PAYMENTS.labels(bank, status)
for name in INCIDENTS:
    INCIDENT_ACTIVE.labels(name).set(0)

current_incident = None


def run_traffic():
    """Make payments forever, count each one and write it to the log."""
    rng = random.Random()
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", buffering=1) as log:
        while True:
            tx = make_transaction(rng, datetime.now(timezone.utc), current_incident)
            PAYMENTS.labels(tx["bank"], tx["status"]).inc()
            DURATION.observe(tx["duration_ms"] / 1000)
            log.write(json.dumps(tx) + "\n")
            time.sleep(1 / PAYMENTS_PER_SECOND)


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, content_type="application/json"):
        if isinstance(body, dict):
            body = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/health":
            alive = traffic.is_alive()
            self.reply(200 if alive else 503, {"status": "up" if alive else "down"})
        elif path == "/metrics":
            self.reply(200, generate_latest(), CONTENT_TYPE_LATEST)
        else:
            self.reply(404, {"error": "not found"})

    def do_POST(self):
        global current_incident
        url = urlparse(self.path)
        kind = parse_qs(url.query).get("type", [""])[0]
        if url.path != "/incident" or kind not in (*INCIDENTS, "none"):
            self.reply(400, {"error": f"use /incident?type= one of {[*INCIDENTS, 'none']}"})
            return
        current_incident = None if kind == "none" else kind
        for name in INCIDENTS:
            INCIDENT_ACTIVE.labels(name).set(name == current_incident)
        self.reply(200, {"incident": kind})

    def log_message(self, *args):
        pass  # keep the terminal quiet


if __name__ == "__main__":
    traffic = threading.Thread(target=run_traffic, daemon=True)
    traffic.start()
    print("Payment service running on port 8000", flush=True)
    ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
