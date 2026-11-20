"""Thermal and pre-pop moisture updates for one lumped kernel."""

import math

from .kernel import KernelParameters, KernelState


def advance_lumped_temperature(
    temperature_k: float,
    environment_temperature_k: float,
    dt_s: float,
    time_constant_s: float,
) -> float:
    """Advance Newton-style heating exactly over one constant-environment step."""

    if dt_s < 0.0:
        raise ValueError("dt_s must be non-negative")
    if time_constant_s <= 0.0:
        raise ValueError("time_constant_s must be positive")

    # Exact solution of dT/dt = (T_environment - T) / tau.
    decay = math.exp(-dt_s / time_constant_s)
    return environment_temperature_k + (temperature_k - environment_temperature_k) * decay


def advance_kernel_thermal(
    state: KernelState,
    parameters: KernelParameters,
    environment_temperature_c: float,
    dt_s: float,
) -> None:
    """Update one kernel's temperature, moisture, and elapsed time in place."""

    if dt_s < 0.0:
        raise ValueError("dt_s must be non-negative")

    environment_temperature_k = environment_temperature_c + 273.15
    state.temperature_k = advance_lumped_temperature(
        temperature_k=state.temperature_k,
        environment_temperature_k=environment_temperature_k,
        dt_s=dt_s,
        time_constant_s=parameters.heat_time_constant_s,
    )

    # Effective exponential approximation fitted to the measured pre-pop loss.
    state.moisture_db *= math.exp(-parameters.moisture_drying_rate_s * dt_s)
    state.elapsed_s += dt_s


def time_to_temperature(
    initial_temperature_c: float,
    target_temperature_c: float,
    environment_temperature_c: float,
    time_constant_s: float,
) -> float:
    """Return the exact time to reach a target under constant Newton heating."""

    if time_constant_s <= 0.0:
        raise ValueError("time_constant_s must be positive")
    if not initial_temperature_c < target_temperature_c < environment_temperature_c:
        raise ValueError("target must be between initial and environment temperatures")

    ratio = (environment_temperature_c - target_temperature_c) / (
        environment_temperature_c - initial_temperature_c
    )
    return -time_constant_s * math.log(ratio)
