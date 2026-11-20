"""Small, explicit data structures for the first single-kernel model."""

from dataclasses import dataclass
import math


@dataclass(frozen=True, slots=True)
class KernelParameters:
    """Parameters for one kernel in the 200 C hot-air reference case."""

    # Initial moisture is kg water per kg dry solid (dry basis).
    initial_moisture_db: float = 0.148

    # Effective thermal time constant fitted to the 14.8% d.b. reference row.
    heat_time_constant_s: float = 39.4

    # The reference heating condition and observed mean rupture point.
    reference_air_temperature_c: float = 200.0
    reference_popping_temperature_c: float = 184.3
    reference_popping_time_s: float = 95.0

    # The 1995 model reports about 17% pre-pop moisture loss in 200 C air.
    prepop_moisture_fraction: float = 0.83

    # Nominal differential rupture pressure, within the reported 655–724 kPa range.
    critical_pressure_difference_pa: float = 680_000.0

    # Ambient pressure for the reference experiment.
    ambient_pressure_pa: float = 101_325.0

    @property
    def moisture_drying_rate_s(self) -> float:
        """Effective first-order rate fitted to the 17% loss over 95 seconds."""

        return -math.log(self.prepop_moisture_fraction) / self.reference_popping_time_s


@dataclass(slots=True)
class KernelState:
    """Values that change while one kernel is being simulated."""

    # Internal temperature is stored in kelvin for unit consistency.
    temperature_k: float

    # Current moisture is stored on a dry basis (kg water / kg dry solid).
    moisture_db: float

    # Elapsed simulation time for this kernel.
    elapsed_s: float = 0.0

    # The pericarp stays intact until the modeled pressure threshold is crossed.
    pericarp_intact: bool = True

    # These are populated once rupture occurs.
    rupture_time_s: float | None = None
    rupture_temperature_k: float | None = None

    # Expansion advances separately after the rupture event.
    expansion_elapsed_s: float = 0.0
    expansion_progress: float = 0.0
    expansion_complete: bool = False


def create_kernel(
    parameters: KernelParameters,
    initial_temperature_c: float = 25.0,
) -> KernelState:
    """Create a kernel at room temperature with its initial moisture."""

    return KernelState(
        temperature_k=initial_temperature_c + 273.15,
        moisture_db=parameters.initial_moisture_db,
    )
