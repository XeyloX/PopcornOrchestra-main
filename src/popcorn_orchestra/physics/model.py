"""Couple the kernel's internal model and its rupture condition."""

from .kernel import KernelParameters, KernelState
from .pressure import differential_pressure_pa
from .thermal import advance_kernel_thermal


def advance_kernel(
    state: KernelState,
    parameters: KernelParameters,
    environment_temperature_c: float,
    dt_s: float,
) -> bool:
    """Advance one kernel; return True only on the step where its hull ruptures."""

    if not state.pericarp_intact:
        return False

    advance_kernel_thermal(state, parameters, environment_temperature_c, dt_s)

    # The water-activity fit is based on 125–180 C data; P_sat is fitted for 150–200 C.
    # We evaluate it from 150 C onward and use a small, documented extrapolation
    # through the measured popping range (roughly 182–187 C).
    temperature_c = state.temperature_k - 273.15
    if temperature_c < 150.0:
        return False

    pressure_difference = differential_pressure_pa(
        temperature_k=state.temperature_k,
        moisture_db=state.moisture_db,
        ambient_pressure_pa=parameters.ambient_pressure_pa,
    )

    if pressure_difference >= parameters.critical_pressure_difference_pa:
        state.pericarp_intact = False
        state.rupture_time_s = state.elapsed_s
        state.rupture_temperature_k = state.temperature_k
        return True

    return False
