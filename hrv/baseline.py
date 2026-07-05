"""Personalized HRV baseline computation using a rolling 30-day window."""

from datetime import date, timedelta
from statistics import mean, stdev


def compute_baseline(
    daily: list[dict],
    reference_date: date | None = None,
    window_days: int = 30,
) -> dict:
    """Compute baseline HRV statistics from the most recent N days.

    Args:
        daily: List of daily HRV dicts (date, hrv, count), sorted by date.
        reference_date: The date to compute baseline relative to.
            Defaults to the latest date in the data.
        window_days: Number of days to use for the baseline window.

    Returns:
        Dict with keys: mean, std, window_start, window_end, n_days.
    """
    if not daily:
        return {"mean": 0.0, "std": 0.0, "window_start": None, "window_end": None, "n_days": 0}

    if reference_date is None:
        reference_date = daily[-1]["date"]

    window_start = reference_date - timedelta(days=window_days - 1)

    hrv_values = [d["hrv"] for d in daily if window_start <= d["date"] <= reference_date]

    if len(hrv_values) < 3:
        return {
            "mean": 0.0,
            "std": 0.0,
            "window_start": window_start,
            "window_end": reference_date,
            "n_days": len(hrv_values),
        }

    return {
        "mean": mean(hrv_values),
        "std": stdev(hrv_values),
        "window_start": window_start,
        "window_end": reference_date,
        "n_days": len(hrv_values),
    }
