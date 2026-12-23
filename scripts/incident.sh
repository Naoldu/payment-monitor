#!/usr/bin/env bash
# Break the fake service on purpose, or fix it.
# Usage: ./scripts/incident.sh bank_outage | gateway_timeout | none
set -euo pipefail
URL="${URL:-http://localhost:8000}"
case "${1:-}" in
  bank_outage | gateway_timeout | none) ;;
  *) echo "Usage: $0 bank_outage | gateway_timeout | none"; exit 1 ;;
esac
curl -fsS -X POST "$URL/incident?type=$1"
echo
