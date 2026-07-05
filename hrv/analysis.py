"""Generate comprehensive dashboard data for the stress analysis web UI.

Produces dashboard_data.json, dashboard_data.js, and copies the dashboard
HTML to the output directory.
"""

import json
import shutil
from datetime import date, datetime, timedelta
from pathlib import Path
from statistics import mean

from .parser import parse_all
from .cleaner import clean_hrv
from .aggregator import daily_hrv
from .baseline import compute_baseline
from .stress import compute_stress
from .hr_processor import minute_hr, daily_hr_stats, hr_circadian

_PROJECT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = _PROJECT_DIR / "output"
STATIC_DIR = _PROJECT_DIR / "static"
DASHBOARD_HTML = "dashboard.html"


def _trend_label(recent: list[dict]) -> str:
    if len(recent) < 6:
        return "数据不足"
    latest = [d["stress"] for d in recent[-3:]]
    prior = [d["stress"] for d in recent[-6:-3]]
    diff = mean(latest) - mean(prior)
    if diff > 5:
        return "上升 ↑"
    elif diff < -5:
        return "下降 ↓"
    return "平稳 →"


def generate(xml_path: str, out_dir: str | None = None) -> dict:
    """Generate dashboard data from Apple Health XML.

    Writes dashboard_data.json, dashboard_data.js, and dashboard.html
    to out_dir. Returns the data dict.
    """
    print("Parsing HRV + Heart Rate records ...")
    raw_hrv, raw_hr = parse_all(xml_path)
    print(f"  HRV: {len(raw_hrv)} records, HR: {len(raw_hr)} records")

    # ── HRV / Stress ──
    clean = clean_hrv(raw_hrv)
    if not clean:
        raise SystemExit("No valid HRV records found.")

    daily = daily_hrv(clean)
    latest_date = daily[-1]["date"]
    bl = compute_baseline(daily, reference_date=latest_date)

    readings: list[dict] = []
    for r in clean:
        result = compute_stress(r["hrv"], bl["mean"], bl["std"])
        dt = r["date"]
        readings.append({
            "datetime": dt.strftime("%Y-%m-%d %H:%M:%S"),
            "date": dt.strftime("%Y-%m-%d"),
            "hour": dt.hour,
            "hrv": result["hrv"],
            "z_score": result["z_score"],
            "stress": result["stress"],
        })

    daily_stress: list[dict] = []
    for d in daily:
        result = compute_stress(d["hrv"], bl["mean"], bl["std"])
        daily_stress.append({
            "date": str(d["date"]),
            "hrv": result["hrv"],
            "z_score": result["z_score"],
            "stress": result["stress"],
            "readings": d["count"],
        })

    by_hour: dict[int, list[float]] = {h: [] for h in range(24)}
    for r in readings:
        by_hour[r["hour"]].append(r["stress"])

    circadian = _build_circadian(by_hour)

    latest = daily_stress[-1]
    trend = _trend_label(daily_stress)

    # ── Heart Rate ──
    print("Processing Heart Rate ...")

    # Per-minute aggregation (today only, for chart)
    today_str = str(latest_date)
    today_hr_raw = [r for r in raw_hr if r["date"].strftime("%Y-%m-%d") == today_str]
    today_minutes = minute_hr(today_hr_raw)

    # Daily stats (resting HR trend)
    daily_hr = daily_hr_stats(raw_hr)

    # Circadian HR pattern
    hr_circ = hr_circadian(raw_hr)

    # Today's HR summary
    today_hr_vals = [r["hr"] for r in today_hr_raw]
    hr_summary = {}
    if today_hr_vals:
        sv = sorted(today_hr_vals)
        n = len(sv)
        hr_summary = {
            "resting_hr": round(sv[int(n * 0.1)], 0),
            "min_hr": round(min(sv), 0),
            "max_hr": round(max(sv), 0),
            "avg_hr": round(mean(sv), 0),
        }

    today_hr_entry = next((d for d in daily_hr if d["date"] == today_str), None)

    data = {
        "summary": {
            "date": latest["date"],
            "hrv": latest["hrv"],
            "stress": latest["stress"],
            "z_score": latest["z_score"],
            "trend": trend,
        },
        "baseline": {
            "mean": round(bl["mean"], 1),
            "std": round(bl["std"], 1),
            "n_days": bl["n_days"],
            "window_start": str(bl["window_start"]),
            "window_end": str(bl["window_end"]),
        },
        "daily": daily_stress,
        "readings": readings,
        "circadian": circadian,
        "heart_rate": {
            "summary": hr_summary,
            "today": today_hr_entry,
            "today_minutes": today_minutes,
            "daily": daily_hr,
            "circadian": hr_circ,
        },
    }

    if out_dir:
        od = Path(out_dir)
        od.mkdir(parents=True, exist_ok=True)

        json_path = od / "dashboard_data.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        js_path = od / "dashboard_data.js"
        js_json = json.dumps(data, ensure_ascii=False)
        with open(js_path, "w", encoding="utf-8") as f:
            f.write(f"window.DASHBOARD_DATA = {js_json};\n")

        html_src = STATIC_DIR / DASHBOARD_HTML
        html_dst = od / DASHBOARD_HTML
        if html_src.exists():
            shutil.copy2(html_src, html_dst)

        print(f"JSON → {json_path}")
        print(f"JS   → {js_path}")
        print(f"HTML → {html_dst}")

    print(f"  {len(daily_stress)} days, {len(readings)} readings, "
          f"stress={latest['stress']}, "
          f"resting HR={hr_summary.get('resting_hr', '?')} bpm")

    return data


def _build_circadian(by_hour: dict[int, list[float]]) -> list[dict]:
    from statistics import stdev
    result: list[dict] = []
    for h in range(24):
        values = by_hour[h]
        if len(values) >= 3:
            result.append({
                "hour": h,
                "avg_stress": round(mean(values), 1),
                "median_hrv": 0,
                "std_stress": round(stdev(values), 1),
                "count": len(values),
            })
        else:
            result.append({
                "hour": h,
                "avg_stress": None,
                "median_hrv": None,
                "std_stress": None,
                "count": len(values),
            })
    return result


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Generate dashboard data for stress analysis")
    default_xml = _PROJECT_DIR / "data" / "export.xml"
    parser.add_argument("--xml", default=str(default_xml))
    parser.add_argument("--out", default=str(OUTPUT_DIR), help="Output directory")
    args = parser.parse_args()

    generate(args.xml, args.out)
