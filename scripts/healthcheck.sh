#!/usr/bin/env bash
# Quick health check: is the service up, and are there errors in the log?
# Exit code: 0 = healthy, 1 = problem.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1

URL="${URL:-http://localhost:8000}"
LOG="${LOG:-logs/payments.log}"
PAYMENTS_TO_CHECK=300        # about the last 30 seconds
MAX_PERCENT=10   # same threshold as the Prometheus alert
problem=0

if curl -fsS --max-time 3 "$URL/health" >/dev/null 2>&1; then
  echo "OK    service is up"
else
  echo "FAIL  service is not answering at $URL"
  problem=1
fi

if [[ -s "$LOG" ]]; then
  recent=$(tail -n "$PAYMENTS_TO_CHECK" "$LOG")
  total=$(wc -l <<<"$recent")
  errors=$(grep -c '"status": "error"' <<<"$recent")
  percent=$((errors * 100 / total))
  if ((percent >= MAX_PERCENT)); then
    echo "FAIL  $errors of the last $total payments had errors ($percent%)"
    echo "      most common causes:"
    grep '"status": "error"' <<<"$recent" |
      sed -E 's/.*"bank": "([^"]+)".*"reason": "([^"]+)".*/\1, \2/' |
      sort | uniq -c | sort -rn | head -3
    problem=1
  else
    echo "OK    $errors of the last $total payments had errors ($percent%)"
  fi
else
  echo "FAIL  no log found at $LOG"
  problem=1
fi
exit "$problem"
