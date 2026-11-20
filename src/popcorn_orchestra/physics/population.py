"""Reproducible batches of independently parameterized popcorn kernels."""

from dataclasses import dataclass
import random

from .kernel import KernelParameters, KernelState, create_kernel


# The moisture endpoints are the five experimental moisture conditions
# tabulated by Wu & Schwartzberg (1992). The pressure interval is the
# reported 655–724 kPa range for pericarp rupture.
MOISTURE_RANGE_DB = (0.114, 0.200)
RUPTURE_PRESSURE_RANGE_PA = (655_000.0, 724_000.0)


@dataclass(slots=True)
class KernelInstance:
    """One kernel's fixed parameters and changing thermodynamic state."""

    parameters: KernelParameters
    state: KernelState


def generate_kernels(
    count: int = 100,
    seed: int | None = None,
    initial_temperature_c: float = 25.0,
) -> list[KernelInstance]:
    """Create a reproducible batch of independent kernel models.

    Moisture and rupture threshold are sampled within published experimental
    ranges. Uniform sampling is a transparent first-pass variation choice;
    it is not a claim about the real-world population distribution.

    Pass the same seed to reproduce the same batch. Pass None for a fresh
    randomly seeded batch.
    """

    if count < 1:
        raise ValueError("count must be at least 1")

    rng = random.Random(seed)
    kernels: list[KernelInstance] = []

    for _ in range(count):
        parameters = KernelParameters(
            initial_moisture_db=rng.uniform(*MOISTURE_RANGE_DB),
            critical_pressure_difference_pa=rng.uniform(
                *RUPTURE_PRESSURE_RANGE_PA
            ),
        )
        state = create_kernel(
            parameters=parameters,
            initial_temperature_c=initial_temperature_c,
        )
        kernels.append(KernelInstance(parameters=parameters, state=state))

    return kernels
