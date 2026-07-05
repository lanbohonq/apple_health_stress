"""Stress score computation from HRV data.

Algorithm:
1. Z-Score: (today_hrv - baseline_mean) / baseline_std
2. Sigmoid mapping: 100 / (1 + exp(1.2 * Z))
   Maps Z ∈ [-3, 3] approximately to stress ∈ [97, 8].
"""

from math import exp


def compute_z_score(today_hrv: float, baseline_mean: float, baseline_std: float) -> float:
    """Compute the Z-Score for today's HRV against the baseline."""
    if baseline_std == 0:
        return 0.0
    return (today_hrv - baseline_mean) / baseline_std


def z_to_stress(z: float, k: float = 1.2) -> float:
    """Map Z-Score to stress value (0–100) using sigmoid."""
    return 100.0 / (1.0 + exp(k * z))


def compute_stress(today_hrv: float, baseline_mean: float, baseline_std: float) -> dict:
    """Compute stress score from today's HRV and baseline statistics."""
    z = compute_z_score(today_hrv, baseline_mean, baseline_std)
    stress_val = z_to_stress(z)
    return {
        "hrv": round(today_hrv, 1),
        "baseline_mean": round(baseline_mean, 1),
        "baseline_std": round(baseline_std, 1),
        "z_score": round(z, 2),
        "stress": round(stress_val, 1),
    }
