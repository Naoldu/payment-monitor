"""Creates fake card payments. No real card data is used anywhere."""

MERCHANTS = ["grocery", "electronics", "travel", "streaming", "pharmacy"]
BANKS = ["Bank A", "Bank B", "Bank C", "Bank D"]

# Declines are NORMAL: the system worked and the bank said no.
DECLINE_REASONS = ["insufficient_funds", "expired_card", "suspected_fraud"]
NORMAL_DECLINE_RATE = 0.06

# Errors are TECHNICAL: something in the system is broken.
NORMAL_ERROR_RATE = 0.01

# bank=None means the incident affects every bank.
INCIDENTS = {
    "bank_outage": {"bank": "Bank B", "error_rate": 0.90, "reason": "issuer_unavailable"},
    "gateway_timeout": {"bank": None, "error_rate": 0.40, "reason": "gateway_timeout"},
}


def make_transaction(rng, timestamp, incident=None):
    """Return one fake payment as a dictionary."""
    bank = rng.choice(BANKS)
    error_rate = NORMAL_ERROR_RATE
    error_reason = rng.choice(["issuer_unavailable", "gateway_timeout"])

    if incident:
        rule = INCIDENTS[incident]
        if rule["bank"] in (None, bank):
            error_rate = rule["error_rate"]
            error_reason = rule["reason"]

    roll = rng.random()
    if roll < error_rate:
        status, reason = "error", error_reason
    elif roll < error_rate + (1 - error_rate) * NORMAL_DECLINE_RATE:
        status, reason = "declined", rng.choice(DECLINE_REASONS)
    else:
        status, reason = "approved", "ok"

    # Timeouts are slow; everything else is quick.
    seconds = rng.uniform(2.0, 5.0) if reason == "gateway_timeout" else rng.uniform(0.05, 0.4)

    return {
        "timestamp": timestamp.isoformat(timespec="seconds"),
        "transaction_id": f"tx_{rng.getrandbits(40):010x}",
        "merchant": rng.choice(MERCHANTS),
        "bank": bank,
        "amount_pln": round(rng.uniform(5, 900), 2),
        "status": status,
        "reason": reason,
        "duration_ms": int(seconds * 1000),
    }
