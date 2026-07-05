"""Stress analysis CLI — single-day stress score or full dashboard.

Usage:
    python main.py                           # today's stress
    python main.py --date 2026-07-01         # specific date
    python main.py --dashboard               # generate dashboard (open output/dashboard.html)
    python main.py --xml path/to/export.xml  # custom XML path
"""

import argparse
import json
from datetime import date
from pathlib import Path

from hrv import parse_hrv, clean_hrv, daily_hrv, compute_baseline, compute_stress

_PROJECT_DIR = Path(__file__).resolve().parent
DEFAULT_XML = _PROJECT_DIR / "data" / "export.xml"
DEFAULT_OUT = _PROJECT_DIR / "output" / "stress.json"


def run(xml_path: str, target_date: date | None = None, out_path: str | None = None) -> dict:
    """Run the full pipeline and return the stress result dict."""
    print(f"Parsing HRV records from: {xml_path}")
    raw = parse_hrv(xml_path)
    print(f"  Parsed {len(raw)} raw HRV records")

    clean = clean_hrv(raw)
    print(f"  After cleaning: {len(clean)} records")

    daily = daily_hrv(clean)
    print(f"  Aggregated to {len(daily)} daily values")

    if not daily:
        raise SystemExit("No valid HRV data found.")

    if target_date is None:
        target_date = daily[-1]["date"]

    today_entry = next((d for d in daily if d["date"] == target_date), None)
    if today_entry is None:
        today_entry = daily[-1]
        print(f"  No data for {target_date}, using latest: {today_entry['date']}")

    baseline = compute_baseline(daily, reference_date=target_date)
    print(f"  Baseline window: {baseline['window_start']} ~ {baseline['window_end']}")
    print(f"  Baseline: mean={baseline['mean']:.1f}, std={baseline['std']:.1f}, n={baseline['n_days']}")

    result = compute_stress(today_entry["hrv"], baseline["mean"], baseline["std"])
    result["date"] = str(today_entry["date"])
    result["baseline_n_days"] = baseline["n_days"]
    result["daily_readings"] = today_entry.get("count", 0)

    if out_path:
        out = Path(out_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"\nOutput written to: {out}")

    return result


def main():
    parser = argparse.ArgumentParser(description="Compute stress score from Apple Health HRV data")
    parser.add_argument("--xml", default=str(DEFAULT_XML), help="Path to Apple Health XML export")
    parser.add_argument("--date", help="Target date as YYYY-MM-DD (default: latest available)")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="Output JSON path")
    parser.add_argument("--dashboard", action="store_true", help="Generate dashboard data files")
    args = parser.parse_args()

    target_date = None
    if args.date:
        target_date = date.fromisoformat(args.date)

    if args.dashboard:
        from hrv.analysis import generate as gen_dashboard
        gen_dashboard(args.xml, str(_PROJECT_DIR / "output"))
        return {}

    result = run(args.xml, target_date, args.out)
    print(f"\nResult: date={result['date']}  hrv={result['hrv']}ms  "
          f"stress={result['stress']}/100  z_score={result['z_score']}")
    return result


if __name__ == "__main__":
    main()
