"""A minimal time-based expansion event and empirical geometry references."""

from dataclasses import dataclass

from .kernel import KernelState


@dataclass(frozen=True, slots=True)
class ExpansionParameters:
    """First-pass expansion timing and outer-size reference."""

    # Wu & Schwartzberg report about 33–67 ms; start at the lower end.
    duration_s: float = 1.0 / 30.0

    # Virot & Ponomarenko mean radius: 6.5 mm popped / 3.1 mm kernel.
    outer_radius_scale: float = 6.5 / 3.1


def sample_product_volume_ratio(initial_moisture_db: float) -> float:
    """Return the 1995 empirical sample-level product-volume ratio fit.

    This is a sample-level specific-volume measurement, not a single-flake
    outer-envelope scale. Do not convert it directly to a uniform mesh scale.
    """

    if not 0.076 <= initial_moisture_db <= 0.282:
        raise ValueError("the empirical fit is valid for 0.076–0.282 kg/kg dry-basis moisture")

    moisture = initial_moisture_db
    return -3.79 + 338.0 * moisture - 1015.0 * moisture**2


def advance_expansion(
    state: KernelState,
    parameters: ExpansionParameters,
    dt_s: float,
) -> bool:
    """Advance the post-rupture expansion; return True when it completes."""

    if dt_s < 0.0:
        raise ValueError("dt_s must be non-negative")
    if parameters.duration_s <= 0.0:
        raise ValueError("expansion duration must be positive")
    if state.pericarp_intact:
        return False
    if state.expansion_complete:
        return True

    state.expansion_elapsed_s += dt_s
    state.expansion_progress = min(1.0, state.expansion_elapsed_s / parameters.duration_s)
    state.expansion_complete = state.expansion_progress >= 1.0
    return state.expansion_complete
