"""
billing.py
----------
Parking fee calculation and human-readable duration formatting.

Fee rules (as specified):
  * First hour            -> Rs. 20
  * Every extra hour      -> Rs. 10
  * Part of an hour       -> counted as a full hour
  * Maximum charge        -> Rs. 100
"""

import math

FIRST_HOUR_FEE = 20
EXTRA_HOUR_FEE = 10
MAX_PARKING_FEE = 100


def format_duration(total_seconds):
    """Format seconds as a compact duration, e.g. '1h 30m' or '1d 2h 05m'."""
    total_seconds = max(0, int(total_seconds))
    days, remaining = divmod(total_seconds, 86400)
    hours, remaining = divmod(remaining, 3600)
    minutes = remaining // 60

    parts = []
    if days:
        parts.append(f"{days}d")
    if hours:
        parts.append(f"{hours}h")
    if minutes or not parts:
        parts.append(f"{minutes:02d}m" if parts else f"{minutes}m")
    return " ".join(parts)


def calculate_parking_fee(entry_time, exit_time):
    """
    Calculate billable hours, duration text and the parking fee.

    entry_time / exit_time may be datetime objects or ISO datetime strings.
    Returns a dict with: seconds, hours, duration, fee.
    """
    entry = _as_datetime(entry_time)
    exit_at = _as_datetime(exit_time)

    if exit_at < entry:
        raise ValueError("Exit time cannot be earlier than entry time.")

    total_seconds = (exit_at - entry).total_seconds()
    # A vehicle that stays for 1 second is still charged for the first hour.
    billable_hours = max(1, math.ceil(total_seconds / 3600))
    fee = FIRST_HOUR_FEE + (billable_hours - 1) * EXTRA_HOUR_FEE
    fee = min(fee, MAX_PARKING_FEE)

    return {
        "seconds": int(total_seconds),
        "hours": billable_hours,
        "duration": format_duration(total_seconds),
        "fee": fee,
    }


def _as_datetime(value):
    from datetime import datetime  # local import keeps this module lightweight

    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        return datetime.fromisoformat(value.strip().replace("T", " "))
    raise TypeError("entry_time and exit_time must be datetime or ISO string values")
