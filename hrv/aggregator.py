"""Daily aggregation of HRV records using median."""

from datetime import date
from statistics import median


def daily_hrv(records: list[dict]) -> list[dict]:
    """Aggregate HRV records to one value per day using median.

    Returns:
        List of dicts with keys: date (date), hrv (float),
        count (int — number of readings that day).
    """
    by_day: dict[date, list[float]] = {}
    for r in records:
        d = r["date"].date()
        by_day.setdefault(d, []).append(r["hrv"])

    return [
        {"date": d, "hrv": median(values), "count": len(values)}
        for d, values in sorted(by_day.items())
    ]
