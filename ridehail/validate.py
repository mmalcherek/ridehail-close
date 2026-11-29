from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

ALLOWED_STATUSES = {"completed", "cancelled", "refunded"}
ALWAYS_REQUIRED = ["trip_id", "driver_id", "city", "requested_at", "updated_at", "status"]
REQUIRED_UNLESS_CANCELLED = ["completed_at", "distance_km", "fare_pln"]
MAX_MONEY = Decimal("100000000")  # numeric(10,2) mieści < 10^8


def _parse_ts(value: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _parse_decimal(value: str) -> Decimal:
    d = Decimal(value)
    if not d.is_finite() or d < 0 or d >= MAX_MONEY:
        raise InvalidOperation
    return d


def validate(row: dict, valid_cities: set[str]):
    """Zwraca (sparsowany_wiersz, None) albo (None, powód)."""
    r = {k: (row.get(k) or "").strip() for k in ALWAYS_REQUIRED + REQUIRED_UNLESS_CANCELLED}

    for col in ALWAYS_REQUIRED:
        if not r[col]:
            return None, f"missing required field: {col}"

    if r["status"] not in ALLOWED_STATUSES:
        return None, f"invalid status: {r['status']}"

    if r["status"] != "cancelled":
        for col in REQUIRED_UNLESS_CANCELLED:
            if not r[col]:
                return None, f"missing required field: {col}"

    out = dict(r)
    for col in ("requested_at", "updated_at", "completed_at"):
        if r[col]:
            try:
                out[col] = _parse_ts(r[col])
            except ValueError:
                return None, f"invalid timestamp in {col}: {r[col]}"
        else:
            out[col] = None

    for col in ("distance_km", "fare_pln"):
        if r[col]:
            try:
                out[col] = _parse_decimal(r[col])
            except InvalidOperation:
                return None, f"invalid decimal in {col}: {r[col]}"
        else:
            out[col] = None

    if r["city"] not in valid_cities:
        return None, f"unknown city: {r['city']}"

    return out, None