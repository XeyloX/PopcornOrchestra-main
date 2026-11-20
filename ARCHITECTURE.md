# Architecture

## Product direction

Popcorn Orchestra is a custom 3D popcorn simulation. Its first deliverable is a convincing performance driven by a physically motivated kernel model and a rigid-body world. Later, recorded performances can support an AI critic, a learned preference model, and an optimizer that searches for interesting heating schedules.

The AI layer must not complicate the first simulator. The physics is the product foundation.

## Agreed technology and responsibilities

- **Python** owns the popcorn-specific model and application logic.
- **Panda3D** owns the application loop, scene graph, camera, rendering, and input.
- **Panda3D Bullet** owns rigid-body integration, contacts, collisions, friction, and restitution.
- **NumPy** supports numerical calculations and later analysis.

Panda3D and Bullet are integrated, but they have distinct jobs. Bullet knows about bodies and contacts; it does not decide when popcorn kernels heat up or rupture.

## Main subsystems

### 1. Environment and heating

Owns external conditions:

- Ambient or surrounding temperature and heat-transfer conditions
- Heating sources and, eventually, spatially varying heating zones
- Environmental geometry and collision boundaries
- Gravity and other global conditions

The environment supplies each kernel with local heating conditions at its position. Kernel thermodynamics must not depend on a particular pan or pot. Vessel geometry remains configurable and undecided.

### 2. Kernel properties and internal state

Each kernel has individual parameters and evolving internal state.

**Candidate per-kernel properties:** initial mass and dimensions, initial moisture content, pericarp/shell strength, and other variation supported by research.

**Internal state:** temperature, remaining water, pressure or a pressure-related state, and popping state.

Position, orientation, linear velocity, and angular velocity belong to the rigid-body representation. The thermodynamics model may read the body's position to query local heating, but should not maintain a second independently evolving copy of world motion.

### 3. Kernel thermodynamics

Our Python model owns the processes specific to popcorn:

1. Heat entering the kernel
2. Water heating, redistribution, and vaporization at an appropriate level of approximation
3. Pressure development inside the kernel
4. Temperature- and moisture-dependent resistance of the pericarp
5. The rupture decision

The first reduced model is now implemented. It uses:

- Lumped Newton-style heating with a reference-case effective time constant
- An effective pre-pop moisture-loss approximation calibrated to the reported ~17% water loss
- The high-temperature popcorn-grits pressure closure `P_v = P_sat(T) * a_w(T, X)` from Schwartzberg et al. (1995)
- Rupture when internal pressure minus ambient pressure reaches a nominal 680 kPa differential threshold, within the 655–724 kPa range reported by Wu & Schwartzberg (1992)

The single-node moisture value is used as a proxy for local pore-surface moisture. The water-activity fit is based on data through 180°C; the current rupture prediction uses a small extrapolation into the observed 182–187°C popping range. These are explicit v1 approximations, not claims of a fully resolved internal temperature/moisture field. A generic ideal-gas transient alone is not used as the popcorn pressure model.

Moisture is numerical state/property; we do not render water or simulate individual molecules.

### 4. Popping and expansion event

Rupture emits a discrete event containing the pre-pop state and the selected expansion parameters. It connects the internal kernel model to the mechanical and visual representations.

The event may update:

- Visual mesh and its animation
- Collision proxy and inertia approximation
- Remaining mass, accounting for vapor/moisture lost
- Any evidence-based mechanical impulse or contact effect

A mesh swap is an acceptable first visual approximation, but it is not itself a physical expansion model. Likewise, do not add an arbitrary large “steam rocket” impulse: high-speed observations by Virot and Ponomarenko found no rocket effect from vapor ejection in their hot-plate experiment; the observed jump came from a starch “leg” compressed against the surface. The exact motion model must match the environment and evidence.

### 5. Rigid-body world

Bullet owns world-scale mechanics:

- Gravity and integration of position/orientation
- Linear and angular velocity
- Contact detection and response
- Friction and restitution
- Interaction with surfaces and other pieces

The popcorn model tells Bullet when an object changes physical form and supplies any justified impulse or updated collision representation. Bullet then handles the resulting motion and collisions.

### 6. Visual representation

Panda3D renders the objects and environment. Visual meshes and collision shapes need not be identical:

- Detailed, irregular meshes and materials make kernels and popcorn recognizable.
- Simpler collision proxies keep rigid-body simulation practical.
- For irregular popcorn, a compound multi-lobe proxy is the preferred first candidate; a single convex hull is faster but fills the gaps between lobes.
- Camera, lighting, shadows, and effects make the performance readable and compelling.

Rendering must not silently change the physical state.

### 7. Experiment recording (after the first simulator works)

Record enough to replay and compare runs:

- Random seed and initial per-kernel properties
- Heating configuration and schedule
- Model version and simulation parameters
- Popping events and selected trajectories
- Selected frames or clips

Reproducibility is expected within the limits of the physics engine and platform.

## Data flow

1. The environment supplies local heating conditions.
2. The kernel model updates temperature, moisture, and pressure-related state.
3. A rupture condition emits a popping event.
4. The event changes the visual and physical representation.
5. Bullet advances rigid-body motion and resolves contacts.
6. Panda3D renders the updated scene.
7. A later recorder stores the run for analysis and future ML work.

## Shared conventions

- Use SI units internally: metres, kilograms, seconds, pascals, joules, and kelvin. Convert to °C, mm, and other convenient units for display and reports.
- Use Panda3D's Z-up world convention.
- Use a fixed physics timestep for stable, repeatable stepping; the existing smoke demo uses 1/120 s as its starting point.
- Keep physical parameters explicit and documented, not scattered as unexplained constants.
- Keep one owner for each state variable. In particular, Bullet owns world motion; the kernel model owns thermodynamic state.

## Future intelligence layer (not in the first physics milestone)

1. **Critic:** evaluate selected frames/clips and run metadata for qualities such as coherence, symmetry, complexity, rhythm, surprise, and appeal.
2. **Learned predictor:** train a local model from human preferences and/or critic comparisons.
3. **Choreographer:** optimize permitted inputs—especially heating schedules—by running candidate simulations.

API evaluation runs outside the real-time simulation loop, in asynchronous batches. The critic provides preferences, not physical truth or an unquestionable aesthetic score.

## Deliberately open decisions

- Whether the lumped thermal model needs a 1D radial-conduction upgrade
- Refinement of moisture-loss dynamics and pressure relation; remove the small water-activity extrapolation when better data are available
- How to represent pericarp strength and kernel-to-kernel variability
- Calibration of the nominal rupture threshold across varieties and heating modes
- Expansion geometry, mass/inertia change, and contact mechanics
- Final heating geometry and vessel/surface choice
- Collision-proxy complexity and performance limits

Resolve these with evidence and runnable experiments. Do not freeze guesses into architecture prematurely.


## Implemented v1 batch machine

The first integrated machine now connects the batch generator, the single-kernel thermodynamic model, Panda3D, and Bullet.

### Batch generation

- The module src/popcorn_orchestra/physics/population.py exposes generate_kernels(count=100, seed=42).
- Each generated kernel owns independent KernelParameters and KernelState objects.
- Initial moisture is sampled uniformly over the 11.4–20.0% dry-basis experimental conditions used in the current comparison.
- Critical differential rupture pressure is sampled uniformly over 655–724 kPa.
- Reusing a seed reproduces the same parameters. Uniform sampling is an explicit first-pass assumption, not a measured commercial-kernel distribution.
- The thermal time constant is not independently randomized because the current evidence does not establish a population distribution for it.

### Integrated scene

The module src/popcorn_orchestra/machine.py now:

1. Creates a shallow heated-pan scene and a 100-kernel batch.
2. Gives each intact kernel a Bullet sphere collision body and an ellipsoid visual.
3. Advances each kernel's existing thermal, moisture, vapor-pressure, and rupture model.
4. Changes the visual color as the kernel heats.
5. On rupture, replaces the intact Bullet body with a larger spherical collision proxy and a six-lobe popcorn-like visual.
6. Preserves the old body's linear and angular velocity. It adds no arbitrary steam-rocket impulse.
7. Lets Bullet resolve contacts and movement with the larger post-pop proxy.
8. Displays batch counts, average temperature, elapsed simulation time, heating input, speed, and recent pop rate.

The six-lobe appearance is a visual approximation. Its collision proxy is one sphere, not a compound multi-lobe flake. The visible expansion is deliberately stretched to 0.22 real seconds for readability; the independent model expansion clock retains the approximately 34 ms reference duration.

### Heating interpretation and limits

The displayed heat input is the effective surrounding temperature supplied to the existing lumped heating model. Its time constant is calibrated to the 200°C hot-air reference case. It is not yet a calculation of heat conduction from a pan, oil film, or moving air, and changing the input does not recalibrate the heat-transfer coefficient.

The current pan has a visual rim but no physical sidewall. A physical sidewall, pan/oil heat transfer, spatial heating gradients, detailed popcorn collision geometry, mass-loss/inertia updates, and experiment recording remain open work.

