# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project overview

CLI tool that computes a daily stress score (0-100) from Apple Watch HRV (SDNN) data exported as Apple Health XML. Includes a `--dashboard` mode that generates a static ECharts-based HTML dashboard.

**Zero external dependencies** — Python 3.11+ standard library only. The dashboard loads ECharts 5.5 from CDN at runtime.

## Commands

```bash
python main.py                           # today's stress score
python main.py --date 2026-07-01         # specific date
python main.py --dashboard               # generate dashboard → open output/dashboard.html
python main.py --xml path/to/export.xml  # custom XML path
python main.py --out output/result.json  # custom output path
```

No build step, no test runner, no linter configured.

## Architecture

```
main.py                  # CLI entry point (argparse + pipeline orchestration)
hrv/
  __init__.py            # re-exports all public functions
  parser.py              # streaming XML parse (iterparse) → [{date, hrv}, ...]
  cleaner.py             # remove Out-of-range (<5 or >300ms) and duplicate records
  aggregator.py          # group by date, take median HRV per day
  baseline.py            # 30-day rolling window: mean, std of daily medians
  stress.py              # Z-score → sigmoid → 0-100 stress score
  hr_processor.py        # heart-rate: per-minute, daily stats, circadian pattern
  analysis.py            # dashboard data generator (wires full pipeline + HR)
static/dashboard.html    # dashboard HTML template (ECharts + vanilla JS)
data/export.xml          # user-provided Apple Health export (gitignored, ~80MB+)
output/                  # generated files (gitignored: stress.json, dashboard.html, dashboard_data.*)
```

## Pipeline (single-day mode)

`main.run()` chains five stages:

1. **`parse_hrv(xml)`** — streams `export.xml` via `iterparse`, extracts only `HeartRateVariabilitySDNN` records
2. **`clean_hrv(raw)`** — filters values outside [5.01, 299.99] ms, deduplicates by (date, hrv)
3. **`daily_hrv(clean)`** — groups records by date, takes the **median** HRV per day
4. **`compute_baseline(daily, reference_date)`** — computes mean and std of daily median HRV over the 30 days before `reference_date` (requires ≥3 days of data)
5. **`compute_stress(today_hrv, mean, std)`** — `z = (hrv - mean) / std`, then `stress = 100 / (1 + exp(1.2 * z))`. Lower HRV → higher stress score.

Stress categories: 0-29 low, 30-49 somewhat low, 50-64 moderate, 65-79 somewhat high, 80-100 high.

## Dashboard mode

`hrv.analysis.generate()` runs `parse_all()` (single-pass extraction of both HRV and HR records), then computes:
- Daily stress scores across all dates
- Per-reading stress scores (every raw HRV sample mapped through the baseline)
- Circadian stress pattern (avg stress by hour of day)
- Heart rate: per-minute today, daily resting HR (10th percentile), circadian HR

Writes `dashboard_data.json`, `dashboard_data.js` (as `window.DASHBOARD_DATA`), and copies `static/dashboard.html` to `output/`.

## Key design decisions

- **Streaming parse**: `iterparse` with explicit `elem.clear()` keeps memory low on large XML files. Never use `parse()` or `parse_hrv()` on the full file.
- **Median aggregation**: daily HRV uses median (not mean) to reduce outlier influence from a few extreme readings.
- **Baseline is personal**: the 30-day rolling baseline is computed from the user's own data, not population norms.
- **Lower HRV = higher stress**: the sigmoid maps negative Z-scores (below-baseline HRV) to higher stress values. The `k=1.2` steepness gives ~97 stress at Z=-3 and ~8 at Z=+3.
- **No HTTP server**: the dashboard is a static HTML file. Open it directly in a browser.
