"""Run the first single-kernel thermal model and compare it with one experiment."""

from pathlib import Path
import sys

# Allow this file to run directly without requiring PYTHONPATH to be set.
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from popcorn_orchestra.physics.kernel import KernelParameters, create_kernel
from popcorn_orchestra.physics.thermal import advance_kernel_thermal, time_to_temperature


def main() -> None:
    # Reference condition: one kernel in 200 C air, using the 14.8% d.b. row.
    parameters = KernelParameters()
    state = create_kernel(parameters)
    air_temperature_c = parameters.reference_air_temperature_c
    target_temperature_c = parameters.reference_popping_temperature_c

    # Calculate the model's target-crossing time before printing the time history.
    predicted_time_s = time_to_temperature(
        initial_temperature_c=25.0,
        target_temperature_c=target_temperature_c,
        environment_temperature_c=air_temperature_c,
        time_constant_s=parameters.heat_time_constant_s,
    )

    print("POPCORN ORCHESTRA | SINGLE-KERNEL THERMAL MODEL")
    print("Reference: Wu & Schwartzberg (1992), 200 C air, 14.8% moisture d.b.")
    print(f"Effective heating time constant: {parameters.heat_time_constant_s:.1f} s")
    print(f"Reference popping temperature: {target_temperature_c:.1f} C")
    print()
    print(f"{'Time (s)':>10}  {'Kernel temp (C)':>16}  {'Moisture (% d.b.)':>18}")

    # Print the initial condition and then advance in one-second increments.
    print(f"{state.elapsed_s:10.0f}  {state.temperature_k - 273.15:16.2f}  {state.moisture_db * 100:18.2f}")
    while state.elapsed_s < predicted_time_s:
        dt_s = min(1.0, predicted_time_s - state.elapsed_s)
        advance_kernel_thermal(state, parameters, air_temperature_c, dt_s)
        if abs(state.elapsed_s % 10.0) < 1e-9 or state.elapsed_s == predicted_time_s:
            print(
                f"{state.elapsed_s:10.1f}  "
                f"{state.temperature_k - 273.15:16.2f}  "
                f"{state.moisture_db * 100:18.2f}"
            )

    print()
    print(f"Model reaches the reference temperature after {predicted_time_s:.1f} s.")
    print("This demo includes heating and effective pre-pop moisture loss; vapor-pressure")
    print("rupture, expansion, and Bullet motion are covered by later milestones.")
    print("The time constant is a calibration for this hot-air reference case, not a universal property.")


if __name__ == "__main__":
    main()

