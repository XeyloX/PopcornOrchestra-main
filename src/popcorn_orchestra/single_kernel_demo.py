"""Run the single-kernel heat, moisture, pressure, and rupture model."""

from dataclasses import replace
from pathlib import Path
import sys

# Allow this file to run directly without requiring PYTHONPATH to be set.
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from popcorn_orchestra.physics.expansion import ExpansionParameters, advance_expansion, sample_product_volume_ratio
from popcorn_orchestra.physics.kernel import KernelParameters, create_kernel
from popcorn_orchestra.physics.model import advance_kernel
from popcorn_orchestra.physics.pressure import differential_pressure_pa


# Mean values and standard deviations from Wu & Schwartzberg (1992), Table I.
# The experiment used individual kernels in 200 C air.
PUBLISHED_ROWS = (
    (0.114, 188.8, 4.5, 123.0, 64.0),
    (0.148, 184.3, 7.9, 95.0, 27.0),
    (0.160, 181.2, 5.9, 110.0, 64.0),
    (0.187, 181.5, 7.0, 94.0, 46.0),
    (0.200, 181.6, 9.2, 98.0, 57.0),
)


def simulate_kernel(initial_moisture_db: float):
    """Run one kernel until rupture and return its parameters and final state."""

    parameters = replace(
        KernelParameters(),
        initial_moisture_db=initial_moisture_db,
    )
    state = create_kernel(parameters)

    while state.pericarp_intact and state.elapsed_s < 240.0:
        advance_kernel(
            state=state,
            parameters=parameters,
            environment_temperature_c=parameters.reference_air_temperature_c,
            dt_s=0.05,
        )

    return parameters, state


def main() -> None:
    print("POPCORN ORCHESTRA | SINGLE-KERNEL PHYSICS v1")
    print("Model: lumped heating + effective pre-pop drying + vapor-pressure rupture")
    print("Reference setup: 200 C air, 25 C initial kernel, dry-basis moisture")
    print()

    print(
        f"{'Moisture':>10}  {'Model Tpop':>11}  {'Paper Tpop':>15}  "
        f"{'Model time':>11}  {'Paper time':>15}"
    )
    for moisture_db, measured_temperature_c, temperature_sd_c, measured_time_s, time_sd_s in PUBLISHED_ROWS:
        parameters, state = simulate_kernel(moisture_db)
        if state.rupture_time_s is None or state.rupture_temperature_k is None:
            print(f"{moisture_db * 100:9.1f}%  {'NO RUPTURE':>11}")
            continue

        model_temperature_c = state.rupture_temperature_k - 273.15
        print(
            f"{moisture_db * 100:9.1f}%  "
            f"{model_temperature_c:10.2f} C  "
            f"{measured_temperature_c:6.1f} +/- {temperature_sd_c:4.1f} C  "
            f"{state.rupture_time_s:9.1f} s  "
            f"{measured_time_s:6.1f} +/- {time_sd_s:4.1f} s"
        )

    # Show the full state and pressure for the nominal 14.8% reference kernel.
    parameters, state = simulate_kernel(0.148)
    if state.rupture_temperature_k is not None:
        pressure_difference = differential_pressure_pa(
            state.rupture_temperature_k,
            state.moisture_db,
            parameters.ambient_pressure_pa,
        )
        print()
        print("Reference kernel at rupture:")
        print(f"  Time: {state.rupture_time_s:.2f} s")
        print(f"  Temperature: {state.rupture_temperature_k - 273.15:.2f} C")
        print(f"  Remaining moisture: {state.moisture_db * 100:.2f}% d.b.")
        print(f"  Differential pressure: {pressure_difference / 1000:.1f} kPa")
        print(f"  Rupture threshold: {parameters.critical_pressure_difference_pa / 1000:.1f} kPa")

        # Advance the post-rupture event independently of the thermodynamic model.
        expansion_parameters = ExpansionParameters()
        while not state.expansion_complete:
            advance_expansion(state, expansion_parameters, dt_s=0.001)

        print(f"  Expansion duration: {state.expansion_elapsed_s * 1000:.1f} ms")
        print(f"  Outer radius scale reference: {expansion_parameters.outer_radius_scale:.2f}x")
        print(
            "  Sample product-volume ratio reference: "
            f"{sample_product_volume_ratio(parameters.initial_moisture_db):.1f}x"
        )

    print()
    print("Model limits: one lumped temperature; uniform-moisture proxy for pore-surface X;")
    print("a_w fit is extrapolated a few degrees above its 180 C data limit; expansion is only a timed state, not yet a mesh or Bullet body.")


if __name__ == "__main__":
    main()


