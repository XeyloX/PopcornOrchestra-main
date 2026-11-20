# Roadmap

This is a build roadmap, not a time budget. Move to the next item when the current behavior is understood and works well enough to build on.

## Current status

- [x] **Workspace foundation:** Python 3.12.14, Panda3D 1.10.16, Bullet, NumPy 2.5.5, local virtual environment, Git repository, and a runnable 36-body physics demonstration.
- [x] **Single-kernel internal physics v1:** lumped heating, effective pre-pop moisture loss, high-temperature vapor pressure, and differential-pressure rupture. The demo compares five moisture conditions with published 200°C-air means.
- [x] **Batch generation:** reproducible 100-kernel batches with independent moisture and rupture thresholds sampled within documented experimental ranges.
- [x] **First integrated machine:** 100 kernels heat, rupture, transform visually, and continue as Bullet rigid bodies in one interactive Panda3D scene.
- [ ] **Physical fidelity upgrade:** improve heat transfer, expansion geometry, collision proxies, and mechanical response using evidence.

## 1. One kernel: internal physics

- [x] Define KernelParameters and KernelState with explicit SI units and dry-basis moisture.
- [x] Implement a lumped Newton-heating update for a constant environment.
- [x] Add an effective pre-pop moisture-loss approximation based on the reported 17% water loss at the reference condition.
- [x] Implement the popcorn-grits high-temperature water-activity/vapor-pressure correlation.
- [x] Implement a pericarp rupture condition using differential pressure.
- [x] Compare predicted rupture temperature/time against all five published 200°C-air moisture rows; keep the reported scatter visible.
- [ ] Refine moisture drying and pressure closure with better spatial/temperature dependence; remove the extrapolation above the water-activity fit's 180°C limit when better data are available.

**Done when:** one kernel reaches rupture through its modeled state under a controllable heating input, with assumptions and limitations visible. This milestone is complete at a first reduced-model level.

## 2. One kernel: popping and motion

- [x] Define a post-rupture expansion clock (about 34 ms) and keep outer-envelope scale separate from product-volume ratio.
- [x] Choose a recognizable first kernel-to-popcorn visual transformation (six-lobe approximation).
- [x] Replace the intact Bullet body with a larger spherical collision proxy after rupture.
- [x] Preserve pre-pop linear and angular velocity; do not add an unsupported steam-rocket impulse.
- [x] Observe the transformation and post-pop movement in Panda3D.
- [ ] Connect moisture-dependent expansion data to a measured mesh/volume transformation.
- [ ] Build and compare a compound multi-lobe Bullet proxy against a single convex proxy.
- [ ] Account for mass loss and changed inertia.
- [ ] Refine the mechanical response for the selected heating surface and environment.

**Done when:** one kernel heats, ruptures, becomes recognizable popcorn, and behaves coherently in the 3D world. The visual and single-proxy first pass is implemented; physical refinement remains.

## 3. Many kernels and the environment

- [x] Spawn reproducible batches with per-kernel moisture and rupture-threshold variation.
- [x] Run 100 kernels through the same thermal/rupture model in one scene.
- [x] Run complete multi-kernel performances with Bullet collisions and post-pop body swaps.
- [x] Add a basic pan and ground collision surface.
- [ ] Couple each kernel to spatially varying local heating conditions.
- [ ] Add a configurable heating field and controllable zones.
- [ ] Add physical pan sidewalls and compare open, shallow, and deeper arrangements.
- [ ] Replace the current uniform parameter sampling with a measured population distribution when suitable data are available.

**Done when:** many distinct kernels heat and pop at different times and produce an observable 3D performance. The first integrated performance is implemented.

## 4. Experiment recording and presentation

- [ ] Record seed, initial conditions, heating schedule, model version, and popping events.
- [ ] Save selected frames or clips for comparing runs.
- [ ] Improve popcorn assets, materials, lighting, camera, and visual effects.
- [ ] Make the machine launch and reset workflow easy for teammates.

**Done when:** performances can be reproduced, compared, and demonstrated reliably.

## 5. Intelligence layer (later)

- [ ] Define a human-readable aesthetic rubric and collect pairwise preferences.
- [ ] Add asynchronous API critic evaluations of selected frames/clips.
- [ ] Train and evaluate a local preference model on collected data.
- [ ] Let an optimizer propose heating schedules and compare them against baselines.

**Done when:** a local model makes useful evaluated predictions and an optimizer can test candidate performances. This layer must not delay the simulator.

## Working arrangement

- The project lead owns the integrated kernel physics and central repository, working with the assistant on research, modeling, and implementation.
- Teammates can use AI and work in parallel on focused evidence, parameter extraction, assets, or isolated Panda3D demonstrations.
- Do not split the tightly coupled kernel thermodynamics into competing implementations.
- Keep each milestone small and runnable. Record what is researched, assumed, implemented, and actually verified.

