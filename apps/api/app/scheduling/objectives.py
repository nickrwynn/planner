"""Documented scheduling objective weights.

J(S) = wL*L + wD*D + wF*F + wC*C + wP*P + wR*R

Weights are relative priorities, not calibrated production parameters.
Lexicographic dominance is approximated by giving deadline risk the largest
weight, then disruption, then the profile-specific terms.

Effects:
- Raising wL prefers finishing before deadlines even if the day is denser.
- Raising wD keeps accepted sessions near their original start times.
- Raising wF spreads load and preserves recovery (low-stress).
- Raising wC penalizes switching tasks across adjacent slots.
- Raising wP prefers earlier placement inside preferred hours.
- Raising wR pulls high-priority / high-load work earlier (performance).
"""

from __future__ import annotations

PROFILE_WEIGHTS: dict[str, dict[str, float]] = {
    "balanced": {"L": 8.0, "D": 4.0, "F": 3.0, "C": 2.0, "P": 2.0, "R": 2.0},
    "front_loaded": {"L": 8.0, "D": 3.0, "F": 2.0, "C": 2.0, "P": 5.0, "R": 3.0},
    "performance": {"L": 9.0, "D": 2.0, "F": 2.0, "C": 1.0, "P": 2.0, "R": 6.0},
    "low_stress": {"L": 7.0, "D": 4.0, "F": 6.0, "C": 3.0, "P": 2.0, "R": 1.0},
    "deep_work": {"L": 8.0, "D": 3.0, "F": 2.0, "C": 6.0, "P": 2.0, "R": 3.0},
    "custom": {"L": 8.0, "D": 4.0, "F": 3.0, "C": 2.0, "P": 2.0, "R": 2.0},
}


def weights_for(profile: str, custom: dict[str, float] | None = None) -> dict[str, float]:
    base = dict(PROFILE_WEIGHTS.get(profile, PROFILE_WEIGHTS["balanced"]))
    if profile == "custom" and custom:
        for key, value in custom.items():
            if key in base:
                base[key] = float(value)
    return base
