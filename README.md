# Popcorn Orchestra

A three-person engineering project building a physically motivated 3D popcorn simulator, then using its performances as a foundation for machine-learning experiments.

Our guiding principle is **simplify the mathematics, not the phenomenon**. We preserve the important causes of popping without simulating individual molecules.

## Explore the simulation

Follow the model from [heat transfer](src/popcorn_orchestra/physics/thermal.py) and [pressure](src/popcorn_orchestra/physics/pressure.py) to the [interactive batch machine](src/popcorn_orchestra/machine.py). The [architecture notes](ARCHITECTURE.md) describe how the parts fit together. The [roadmap](ROADMAP.md) covers planned work.

## What works now

The first integrated batch machine is implemented in src/popcorn_orchestra/machine.py.

- Generates 100 independent kernels for each batch.
- Gives each kernel its own moisture content, rupture threshold, temperature, and moisture state.
- Uses the existing heating, moisture-loss, vapor-pressure, and rupture model for every kernel.
- Renders the batch in a medium-sized stainless-steel pot with collidable side walls.
- Uses five individually controlled heating zones under the pot; each kernel heats according to its position and the nearby zone strengths.
- Uses one 1024x1024 directional shadow map for kernel and floor shadows.
- Changes kernel color as internal temperature rises.
- Swaps each ruptured kernel for a continuous popcorn-flake visual and a larger Bullet collision proxy.
- Lets Bullet handle gravity, contacts, collisions, and movement after the swap.
- Displays kernel count, pop count, average temperature, simulation time, heater strengths, and pop rate.
- Supports pause, fresh batches, heat adjustment, and simulation-speed adjustment.

The batch generator is physics/population.py. For example:

    from popcorn_orchestra.physics.population import generate_kernels

    kernels = generate_kernels(count=100, seed=42)

The same seed reproduces the same batch. Moisture is sampled between 11.4% and 20.0% dry basis, and rupture pressure between 655 and 724 kPa. These are experimental ranges used as a first-pass variation envelope; uniform sampling is a modeling choice, not a measured commercial-kernel distribution.

The older demo.py remains a generic Panda3D/Bullet smoke test. single_kernel_demo.py remains the numerical comparison against five published moisture conditions.

## Technology

- Python 3.12
- Panda3D 1.10.16 — application, scene graph, camera, rendering
- Panda3D Bullet — rigid-body motion, contacts, collisions
- NumPy 2.5.5 — numerical calculations and later analysis
- Git — version history

## Run the interactive machine (Windows PowerShell)

From the project root:

    $env:PYTHONPATH = (Join-Path (Get-Location) 'src')
    .\.venv\Scripts\python.exe -m popcorn_orchestra.machine

The scripts may also be launched directly with the project virtual environment:

    .\.venv\Scripts\python.exe src\popcorn_orchestra\machine.py
    .\.venv\Scripts\python.exe src\popcorn_orchestra\demo.py
    .\.venv\Scripts\python.exe src\popcorn_orchestra\single_kernel_demo.py
    .\.venv\Scripts\python.exe src\popcorn_orchestra\thermal_demo.py

### Machine controls

| Key | Action |
|---|---|
| SPACE | Pause / resume |
| R | Remove the current batch and generate 100 new kernels |
| 1-5 | Select center, +X, -X, +Y, or -Y heater |
| Q / E | Lower / raise selected heater strength by 10% |
| T / Y / U / I / O | Raise heaters 1 / 2 / 3 / 4 / 5 by 10% |
| G / H / J / K / L | Lower heaters 1 / 2 / 3 / 4 / 5 by 10% |
| - / = | Lower / raise the heater temperature setpoint by 10°C |
| [ / ] | Lower / raise simulation speed |
| W / A / S / D | Move horizontally relative to the camera |
| SHIFT / CTRL | Ascend / descend |
| Arrow keys | Rotate the camera manually; this turns off automatic pot tracking |
| Hold right mouse button | Launch new kernels from the camera toward the cursor (about 2 per second) |
| Hold left mouse button | Place kernels at the cursor's position on the pot floor |
| ESC | Quit |

Camera movement is bounded to the scene and keeps the camera outside the pot; camera rotation uses the arrow keys only. Right-click launches new Bullet kernel actors from the camera toward the cursor anywhere in the viewport at 24 m/s, so they travel as projectiles under gravity rather than applying a direct force to existing kernels. Mouse-created kernels are capped at 200 total to keep the simulation responsive; left-click placement only works when the cursor ray intersects the usable pot floor. The five pads start at full strength; a zero-strength pad is off. A live, translucent heat map inside the pot shows the local temperature: blue is cooler and orange is hotter. The heater field is spatially localized around each pad.

The default batch uses seed 42, a 190°C heater setpoint, and 5x simulation speed. The lower initial temperature slows the first pops while still allowing them to occur. Pressing R advances the seed so a fresh batch has different kernel properties and positions.

The machine also exposes a small runtime API for controllers. Strengths are normalized from `0.0` to `1.0`; heater order is center, +X, -X, +Y, -Y. Call these methods from a Panda3D task or callback while the simulation is running:

    machine.set_heater_strengths([1.0, 0.6, 0.6, 0.4, 0.4])
    machine.set_heater_strength(1, 0.8)  # individually adjust the +X zone
    local_temperature = machine.get_local_heat_temperature_c(x, y)

Equal strengths preserve uniform heating. Unequal strengths create a smooth spatial heat field, changing each kernel's heating rate and resulting pop timing.

## Run the numerical demonstrations

    $env:PYTHONPATH = (Join-Path (Get-Location) 'src')
    .\.venv\Scripts\python.exe -m popcorn_orchestra.single_kernel_demo
    .\.venv\Scripts\python.exe -m popcorn_orchestra.thermal_demo
    .\.venv\Scripts\python.exe -m popcorn_orchestra.demo

## Important model limits

This is an integrated **v1 demonstration**, not yet a validated engineering model of a commercial popcorn maker.

- The kernel heating time constant is calibrated to a 200°C hot-air reference case. Heater zones change an effective local surrounding temperature; they do not yet calculate heat conduction through the real pot, oil, or moving hot air.
- Temperature is lumped into one value per kernel. Moisture loss is an effective pre-pop approximation.
- Internal vapor pressure uses the published popcorn-grits water-activity correlation. Its use near rupture involves extrapolation beyond the correlation's 180°C data limit.
- Kernel-to-kernel variation samples published moisture and rupture-pressure ranges, but the uniform distributions are assumptions that should be replaced if population data become available.
- Popped popcorn is a stylized continuous multi-lobe visual. Bullet uses one larger spherical collision proxy per popped kernel, not a detailed flake collision model.
- The visual expansion is slowed to 0.22 seconds so it can be seen. The separate model expansion timer uses the approximately 34 ms reference duration.
- No arbitrary steam-rocket impulse is added. The old body's velocity is preserved and Bullet resolves the changed collision geometry.
- The pot walls contain kernels but do not yet model oil, realistic heat transfer, or a detailed expansion/contact model.
- Simulation recording and machine learning are not integrated yet.

These limitations are deliberate and visible. The immediate goal is a machine we can run, inspect, discuss, and improve from evidence.

## Set up on another Windows machine

Install Python 3.12 and Git, clone the repository, then open PowerShell in the project root:

    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install --upgrade pip
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe -m pip check

All packages are installed inside the project-local virtual environment.

## Project structure

    PopcornOrchestra/
    ├── README.md
    ├── ARCHITECTURE.md
    ├── ROADMAP.md
    ├── requirements.txt
    ├── .venv/                         # local environment; ignored by Git
    ├── src/popcorn_orchestra/
    │   ├── demo.py                    # generic Panda3D + Bullet smoke demo
    │   ├── machine.py                 # integrated 100-kernel interactive machine
    │   ├── visuals.py                 # reproducible appearance presets and overrides
    │   ├── visuals.json               # editable visual defaults
    │   ├── thermal_demo.py            # heating and moisture trajectory
    │   ├── single_kernel_demo.py      # heat, moisture, pressure, rupture comparison
    │   └── physics/
    │       ├── kernel.py              # kernel parameters and state
    │       ├── population.py          # reproducible batches of independent kernels
    │       ├── thermal.py             # heating and effective pre-pop drying
    │       ├── pressure.py            # high-temperature water-vapor pressure
    │       ├── model.py               # single-kernel update and rupture event
    │       └── expansion.py           # post-rupture timing and geometry references
    ├── assets/                        # visual models and other assets
    └── docs/research/
        └── kernel_physics.md          # papers, measurements, and model choices

## How we work

- Keep one central implementation of the physics.
- Parallel work should provide evidence, assets, or isolated demonstrations—not competing versions of tightly coupled physics.
- Distinguish measured facts, model assumptions, implemented behavior, and verified behavior.
- Keep simulations reproducible by recording seeds and parameters when experiment recording is added.
- Build the AI layer after the simulator produces performances worth evaluating.

See ARCHITECTURE.md, ROADMAP.md, and docs/research/kernel_physics.md.
