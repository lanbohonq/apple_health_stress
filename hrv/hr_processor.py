"""Heart Rate data processing: minute aggregation, resting HR, circadian pattern."""

from datetime import date
from statistics import mean, median


def minute_hr(records: list[dict]) -> list[dict]:
    """Aggregate HR readings to one value per minute (median).

    Returns list of {time: "HH:MM", datetime: "...", hr: float}.
    """
    by_minute: dict[str, list[float]] = {}
    for r in records:
        key = r["date"].strftime("%Y-%m-%d %H:%M")
        by_minute.setdefault(key, []).append(r["hr"])

    return [
        {"datetime": k, "time": k[-5:], "hr": round(median(vals), 0)}
        for k, vals in sorted(by_minute.items())
    ]


def daily_hr_stats(records: list[dict]) -> list[dict]:
    """Compute daily heart rate statistics.

    Resting HR is estimated as the 10th percentile of the day's readings.
    Returns list of {date, resting_hr, min_hr, max_hr, avg_hr, count}.
    """
    by_day: dict[date, list[float]] = {}
    for r in records:
        d = r["date"].date()
        by_day.setdefault(d, []).append(r["hr"])

    result: list[dict] = []
    for d in sorted(by_day):
        vals = sorted(by_day[d])
        n = len(vals)
        # Resting HR ≈ 10th percentile (low activity / sleep readings)
        rest_idx = max(0, int(n * 0.1))
        result.append({
            "date": str(d),
            "resting_hr": round(vals[rest_idx], 0),
            "min_hr": round(min(vals), 0),
            "max_hr": round(max(vals), 0),
            "avg_hr": round(mean(vals), 0),
            "count": n,
        })
    return result


def hr_circadian(records: list[dict]) -> list[dict]:
    """Compute circadian heart rate pattern (median HR by hour).

    Returns list of {hour, median_hr, avg_hr, count} for hours 0-23.
    """
    by_hour: dict[int, list[float]] = {h: [] for h in range(24)}
    for r in records:
        by_hour[r["date"].hour].append(r["hr"])

    result: list[dict] = []
    for h in range(24):
        vals = by_hour[h]
        if len(vals) >= 10:
            result.append({
                "hour": h,
                "median_hr": round(median(vals), 0),
                "avg_hr": round(mean(vals), 1),
                "count": len(vals),
            })
        else:
            result.append({
                "hour": h,
                "median_hr": None,
                "avg_hr": None,
                "count": len(vals),
            })
    return result
