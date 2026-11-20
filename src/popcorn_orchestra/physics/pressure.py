"""High-temperature vapor-pressure correlation for popcorn grits."""

import math


def saturation_pressure_kpa(temperature_k: float) -> float:
    """Pure-water saturation pressure from the 1995 Antoine fit (T in kelvin)."""

    return 1002.2 * math.exp(9.43699 - 3867.44 / (temperature_k - 43.37))


def water_activity(temperature_k: float, moisture_db: float) -> float:
    """Popcorn-grits water activity fit from Schwartzberg et al. (1995)."""

    if moisture_db <= 0.0:
        raise ValueError("moisture_db must be positive")

    # These empirical coefficients use T in kelvin and X in kg water/kg dry solid.
    b = (
        -0.5362
        - 0.001394 * temperature_k
        + 2.0474 * (468.9 - temperature_k) / (477.42 - temperature_k)
    )
    c = 0.2479 + 0.001216 * temperature_k
    f = 0.002004 + 0.3165e-4 * temperature_k

    return b * moisture_db + c * moisture_db / (f + moisture_db)


def internal_vapor_pressure_pa(temperature_k: float, moisture_db: float) -> float:
    """Estimate internal vapor pressure from P_v = P_sat(T) * a_w(T, X)."""

    pressure_kpa = saturation_pressure_kpa(temperature_k) * water_activity(
        temperature_k,
        moisture_db,
    )
    return pressure_kpa * 1000.0


def differential_pressure_pa(
    temperature_k: float,
    moisture_db: float,
    ambient_pressure_pa: float = 101_325.0,
) -> float:
    """Return internal vapor pressure minus ambient pressure."""

    return internal_vapor_pressure_pa(temperature_k, moisture_db) - ambient_pressure_pa
