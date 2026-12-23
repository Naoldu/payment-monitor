# Payment monitor

A practice project that spots failing card payments and shows what to check first.
All data is simulated. Built with the help of Claude Code.

![Error rate chart](reports/error_rate.png)

**Declined** means the bank said no (for example, not enough money). That is normal.
**Error** means something technical broke. This project alerts on errors only.

## Part 1: find incidents in a log (Python)

You need [Python](https://www.python.org/downloads/). On Windows type `py` instead of `python`.

```
python -m pip install -r requirements.txt
python scripts/generate_logs.py
python scripts/detect_incidents.py
```

The first script writes 7,200 fake payments. The second finds the incidents and
saves a report and a chart in `reports/`.

## Part 2: watch a live service (Prometheus and Grafana)

You need [Docker](https://www.docker.com/products/docker-desktop/), or a GitHub Codespace, where it is already installed.

```
docker compose up -d --build
```

- Grafana dashboard: http://localhost:3000/d/payments
- Prometheus alerts: http://localhost:9090/alerts

Break a bank, wait about a minute and a half, and watch the alerts fire (use Linux, WSL, Git Bash or a Codespace):

```
bash scripts/incident.sh bank_outage
bash scripts/healthcheck.sh
bash scripts/incident.sh none
```

`gateway_timeout` is the other incident you can try. Stop everything with `docker compose down`.

## How it fits together

| Part | Job |
|---|---|
| `app/simulator.py` | Makes one fake payment, healthy or broken |
| `app/server.py` | Runs payments all the time and publishes the numbers |
| `prometheus/alerts.yml` | The alert rules |
| `grafana/` | The dashboard |
| `scripts/healthcheck.sh` | Quick check: is it up, are there errors, which bank? |
| `scripts/detect_incidents.py` | Finds past incidents and writes the report |

## Decisions to make your own

The limits are at the top of `scripts/detect_incidents.py`. Try changing them:

- Should an alert start at 10% errors, or 5%?
- When does it become critical?
- How many minutes should it average? Fewer is faster, but gives more false alarms.
