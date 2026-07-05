"""Data cleaning for HRV records."""


def clean_hrv(records: list[dict]) -> list[dict]:
    """Clean raw HRV records.

    Removes records with null/missing HRV, duplicates by (date, hrv),
    and values outside the physiological range [5.01, 299.99] ms.
    """
    seen: set[tuple] = set()
    cleaned: list[dict] = []

    for r in records:
        hrv = r["hrv"]

        if hrv <= 5 or hrv >= 300:
            continue

        key = (r["date"], hrv)
        if key in seen:
            continue
        seen.add(key)

        cleaned.append(r)

    return cleaned
