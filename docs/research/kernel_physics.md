# Kernel Physics — Research Notes

This is a working research notebook. It separates measured findings from modeling choices. Numerical values belong to the cited samples and heating conditions; they are not universal constants for every popcorn variety.

## Physical sequence

1. Heat enters the kernel.
2. Internal temperature rises while the pericarp limits moisture escape.
3. Water vapor pressure and stresses develop; starch softens and changes mechanically.
4. The pericarp and internal starch structure resist the developing stress.
5. Failure releases confinement. Water vapor expands starch into a porous flake.
6. The new piece interacts with its environment through contact, gravity, collisions, and—when a starch leg presses against a surface—contact-driven takeoff.

Moisture is an important numerical property/state. We do not need to render water or simulate individual molecules.

## Primary research anchors

### Hoseney, Zeleznak & Abdelrahman (1983) — mechanism

R. C. Hoseney, K. Zeleznak, and A. Abdelrahman, “Mechanism of popcorn popping,” *Journal of Cereal Science* 1 (1983), 43–52. DOI: [10.1016/S0733-5210(83)80007-1](https://doi.org/10.1016/S0733-5210(83)80007-1).

- Describes the pericarp as a pressure vessel and reports popping around 177°C, associated with an internal pressure of roughly 135 psi.
- Finds that the first break in the pericarp affects final popped volume more strongly than subsequent breaks.
- Identifies superheated internal water as the driver for expansion after rupture.
- The 1992 follow-up explains that the 135 psia figure is based on a pure-water saturated-vapor estimate; it is not a direct internal-pressure measurement and neglects some kernel structure/solid-volume effects.

### Wu & Schwartzberg (1992) — popping behavior, moisture loss, and expansion

P. Johnny Wu and Henry G. Schwartzberg, “Popping Behavior and Zein Coating of Popcorn,” *Cereal Chemistry* 69(5) (1992), 567–573. [Full PDF](https://www.cerealsgrains.org/publications/cc/backissues/1992/Documents/69_567.pdf).

**Pressure and rupture**

- Reports internal pressure around 110–120 psia and differential pressure across the pericarp around 95–105 psi. The differential is the relevant pressure load for a rupture model.
- Converted values: about 758–827 kPa absolute internally, or about 655–724 kPa differential after accounting for ambient pressure.
- Describes the pericarp as the strongest element in an intact kernel. Damage to the pericarp strongly reduces expansion.
- With suitable moisture, intact kernels pop soon after reaching roughly 185°C in 200–230°C fluidized air.

**Temperature/time reference data**

For commercial yellow popcorn heated individually in a modified hot-air popper with 200°C inlet air:

| Initial moisture (% dry basis) | Mean kernel weight | Mean popping temperature | Mean popping time | Mean temperature drop |
|---:|---:|---:|---:|---:|
| 11.4 | 143.6 ± 20.4 mg | 188.8 ± 4.5°C | 123 ± 64 s | 6.0 ± 2.0°C |
| 14.8 | 140.2 ± 21.0 mg | 184.3 ± 7.9°C | 95 ± 27 s | 5.7 ± 1.2°C |
| 16.0 | 138.4 ± 27.3 mg | 181.2 ± 5.9°C | 110 ± 64 s | 6.0 ± 2.9°C |
| 18.7 | 139.4 ± 25.7 mg | 181.5 ± 7.0°C | 94 ± 46 s | 6.2 ± 2.3°C |
| 20.0 | 141.2 ± 18.5 mg | 181.6 ± 9.2°C | 98 ± 57 s | 5.4 ± 2.8°C |
| Overall | 140.6 ± 23.0 mg | 183.5 ± 7.7°C | 104 ± 55 s | 5.8 ± 2.4°C |

These are means with large kernel-to-kernel variation. They are useful calibration targets for this air-heating setup, not universal timers.

**Pre-pop moisture loss**

- Roughly 16–19% of the kernel's initial water evaporates before popping in the reported conditions.
- For 211°C air, Table V reports normalized pre-pop drying rates of 0.24, 0.28, 0.25, 0.28, and 0.36 min⁻¹ for initial moisture contents 7.6, 13.8, 16.7, 21.9, and 28.2% dry basis, respectively.
- Converted to s⁻¹ these are approximately 0.00400, 0.00467, 0.00417, 0.00467, and 0.00600. The underlying rates came from linear regressions of batch mass-loss measurements over 10–50 s; they are not directly fitted exponential-decay constants. For ordinary moisture levels up to 21.9% db, the normalized rates cluster around 0.24–0.28 min⁻¹ (0.0040–0.0047 s⁻¹); at 28.2% db the rate is 0.36 min⁻¹ (0.0060 s⁻¹). Treat a first-order `dX/dt = -kX` law only as an approximation to those limited-interval measurements, and only for a comparable heating mode.

**Directly measured expansion ratios**

Table VI reports directly measured expansion ratio (10 replications) in 211°C air:

| Initial moisture (% dry basis) | Measured expansion ratio |
|---:|---:|
| 7.61 | 15.90 |
| 13.77 | 24.69 |
| 16.69 | 22.40 |
| 21.89 | 22.43 |
| 28.17 | 10.51 |

The highest value in this particular experiment is around 13.8% db. Do not assume this optimum is universal; other varieties and studies report different optima. The paper defines ER as final specific product volume divided by initial specific volume. It uses 1-mm glass-bead displacement to measure actual product volume, explicitly not bulk volume. These are sample-level specific-volume measurements, not a per-kernel shape measurement. The result is a bead-scale product/displacement volume, not the full outer bounding envelope of an irregular flake.

**Expansion timing and energy balance**

- High-speed video at 30 frames/s showed the active popping event takes about 1/30 to 1/15 s (roughly 33–67 ms). Measured kernel-boundary speeds ranged from 1.8 to 34.5 cm/s.
- The mean temperature drop at popping was about 5.8°C. The paper's enthalpy balance explains that evaporative cooling is largely counterbalanced by heat released during starch melt/solidification. A model that subtracts only water's latent heat will overstate the cooling.
- The paper describes a central vapor-filled pore and sequential expansion of pores through the starch structure.

### Wu & Schwartzberg (1994) — vapor pressure in starch-based puffing

P. J. Wu and H. G. Schwartzberg, “Determination of vapor pressure in vapor-induced puffing,” *AIChE Journal* 40 (1994), 160–165. DOI: [10.1002/aic.690400118](https://doi.org/10.1002/aic.690400118).

- Measured water-vapor pressure for cornstarch and popcorn grits between 100 and 180°C at different moisture contents.
- Water fugacity changes with temperature and moisture, likely due to melting/partial melting of starch.
- Noncondensible gases are produced by heating popcorn grits above 150°C.
- Warns that high-temperature vapor pressure cannot be reliably estimated by simply extrapolating ordinary sorption isotherms or heat-of-sorption values.

**Modeling consequence:** `P_v = a_w(T, X) * P_sat(T)` is a useful thermodynamic structure only when `a_w(T, X)` comes from appropriate high-temperature popcorn/starch data. A bare ideal-gas calculation or room-temperature water-activity curve is not a validated pressure model.

### Schwartzberg, Wu, Nussinovitch & Mugerwa (1995) — detailed pore-expansion model

“Modelling deformation and flow during vapor-induced puffing,” *Journal of Food Engineering* 25 (1995), 329–372. DOI: [10.1016/0260-8774(94)00015-2](https://doi.org/10.1016/0260-8774(94)00015-2).

Models vapor-filled pores expanding in molten/pseudoplastic starch, coupling pore-growth equations, rheology, moisture diffusion, vapor pressure, mass balance, and enthalpy balance. It is a valuable mechanistic reference, but several yield/failure/surface-tension properties were hypothetical or adjusted to match known popcorn expansion. It is too parameter-heavy and underconstrained for our first implementation. We can borrow specific mechanisms later without implementing the whole PDE model now.

The pressure fit used in the first model is transcribed from Table 1 of Schwartzberg et al. (1995):

\[
P_v = P^*(T)\,a_w(T,X_c)
\]

\[
P^*(T)=1002.2\exp\left(9.43699-\frac{3867.44}{T-43.37}\right)\quad\text{kPa}
\]

\[
a_w(T,X_c)=B(T)X_c+\frac{C(T)X_c}{F(T)+X_c}
\]

\[
B(T)=-0.5362-0.001394T+2.0474\frac{468.9-T}{477.42-T},\quad
C(T)=0.2479+0.001216T,\quad
F(T)=0.002004+0.3165\times10^{-4}T.
\]

Here `T` is kelvin and `X_c` is local dry-basis moisture at the pore surface (kg water/kg dry solids). `B` and `C` have units kg dry solids/kg water; `F` has units kg water/kg dry solids. `P*` is the pure-water saturation pressure; `a_w` is the popcorn-grits water-activity fit. The `a_w` fit is based on 125–180°C data and `X_c` approximately 0.074–0.282; the `P*` Antoine fit is based on steam tables at 150–200°C. At 180°C and `X_c=0.17`, the fit gives approximately 757 kPa absolute, consistent with the measured pressure scale. Our first single-node model uses bulk moisture as a proxy for local pore-surface moisture and extrapolates `a_w` a few degrees above 180°C to reach the observed rupture range. This is an explicit reduced-model assumption, not a fully resolved moisture-diffusion model.
The same paper summarizes empirical fits from Wu (1991): for initial dry-basis moisture X_s in 0.076–0.282 kg/kg, moisture at the start of expansion is approximately X_0 = 0.83 X_s; popping-start temperature is about 181°C for X_s >= 0.16, and 181 + 160(0.16 - X_s)°C below 0.16; and the measured particle expansion ratio is fitted (with one outlier excluded) by ER = -3.79 + 338 X_s - 1015 X_s^2. These are empirical correlations for the tested popcorn, not universal laws. The paper also states that kernel pressure is roughly 800 kPa at 180–190°C. Its pressure closure is P_v = P_sat(T) * a_w(T, X): P_sat is fitted to steam tables, while the high-temperature popcorn-grits water-activity relation is based on Wu's 1991 RIFE measurements (125–180°C; dry-basis moisture roughly 0.074–0.282). The detailed pore-expansion model uses many additional fitted or hypothetical material properties, so we should borrow only the pressure closure and empirical targets initially.

### Byrd & Perona (2005) — popping kinetics

J. E. Byrd and M. J. Perona, “Kinetics of Popping of Popcorn,” *Cereal Chemistry* 82 (2005), 53–59. DOI: [10.1094/CC-82-0053](https://doi.org/10.1094/CC-82-0053).

- Measured individual-kernel popping lifetimes in oil at 180–250°C and in an air popper at 202°C.
- Their model uses Newton-law heat transfer into a kernel and a population distribution of critical pressures; popping becomes more likely as internal aqueous-vapor pressure exceeds a kernel's critical pressure.
- Predicted minimum popping temperatures of 181 ± 2°C in oil and 187 ± 2°C in air.

**Modeling consequence:** a first-order lumped heating model is a defensible starting approximation. Kernel-to-kernel rupture variation should later come from a distribution of physical thresholds, not arbitrary pop timers.

### Roshdy, Hayakawa & Daun (1984) — time and temperature

T. H. Roshdy, K. Hayakawa, and H. Daun, “Time and temperature parameters of corn popping,” *Journal of Food Science* 49 (1984), 1412–1414, 1418. DOI: [10.1111/j.1365-2621.1984.tb12810.x](https://doi.org/10.1111/j.1365-2621.1984.tb12810.x).

For commercial popcorn at 14.0% moisture in a continuous hot-air popper, individual popping times ranged from 35–120 s while chamber air ranged from 196–277°C. Average kernel-center temperature at rupture was about 187°C. The paper reports empirical heat-transfer parameters. This reinforces that time-to-pop depends strongly on the heating apparatus, not just a single critical temperature.

### Shimoni, Dirks & Labuza (2002) — moisture changes the hull

E. Shimoni, E. M. Dirks, and T. P. Labuza, “The Relation Between Final Popped Volume of Popcorn and Thermal–Physical Parameters,” *LWT – Food Science and Technology* 35 (2002), 93–98. DOI: [10.1006/fstl.2001.0823](https://doi.org/10.1006/fstl.2001.0823).

- Tested 6.7–16.5% moisture, dry basis; maximum popped volume in their experiment occurred at 15.5% db.
- Pericarp melting/softening temperature decreased by about 7°C across the tested moisture range, while unpopped-endosperm melting temperature/Tg did not show the same significant moisture effect.
- Supports the idea that moisture influences both available vapor and shell strength/softening. A later model should not treat moisture as only “more steam.”

### Karababa (2006) — popcorn kernel geometry

E. Karababa, “Physical properties of popcorn kernels,” *Journal of Food Engineering* 72 (2006), 100–107. DOI: [10.1016/j.jfoodeng.2004.11.028](https://doi.org/10.1016/j.jfoodeng.2004.11.028).

Across 8.95–17.12% moisture, dry basis, reported kernel length increased from 8.18 to 9.14 mm, width 5.71 to 6.32 mm, thickness 3.65 to 4.90 mm, and kernel volume 73.24 to 125.14 mm³. True density decreased from 1.304 to 1.224 g/cm³. These are useful geometry priors; choose values matching our selected moisture range rather than treating them as one exact kernel.

### Tian, Buriak & Eckhoff (2001) — single-kernel popped volume

Y. Tian, P. Buriak, and S. R. Eckhoff, “Effect of Hybrid and Physical Properties of Individual Popcorn Kernels on Expansion Volume,” *Cereal Chemistry* 78(5) (2001), 578–582. DOI: [10.1094/CCHEM.2001.78.5.578](https://doi.org/10.1094/CCHEM.2001.78.5.578).

Developed methods to measure density and popped volume of individual kernels across three varieties and several kernel sizes. Variety, sphericity, and density had only minor effects; kernel size had no significant effect, and the linear relationships between those physical properties and expansion volume were weak (R² = 0.28). This is a better source for per-kernel volume variability than treating Wu & Schwartzberg’s sample-level displacement ratio as one flake’s exact scale. The abstract does not provide the numerical single-kernel volume distribution, so those values would need the full paper.

### Virot & Ponomarenko (2015) — critical temperature, expansion geometry, jump and sound

E. Virot and A. Ponomarenko, “Popcorn: critical temperature, jump and sound,” *Journal of the Royal Society Interface* 12 (2015), 20141247. DOI: [10.1098/rsif.2014.1247](https://doi.org/10.1098/rsif.2014.1247). [Open full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC4345489/).

- In their oven experiment, 34% popped at 170°C and 96% at 180°C (50 samples at each temperature); critical temperature was near 180°C for that sample.
- Across 41 measurements, mean kernel-to-flake properties included radius 3.1 ± 0.2 mm to 6.5 ± 0.8 mm, mass 172 ± 30 mg to 165 ± 26 mg, and density 1300 ± 130 to 160 ± 60 kg/m³.
- The paper does not define a directly comparable scalar expansion ratio. From its mean mass and density, the individual-piece volume ratio is approximately `(165/160)/(172/1300) = 7.8×`. This is a derived ratio of means, not a directly reported average; the method used to determine flake density is not specified in the short paper. The inferred volume is close to the sphere volume calculated from the reported mean radius, which supports (but does not prove) treating the radius as an outer-envelope estimate. Mean radius grows from 3.1 to 6.5 mm (about 2.1×), but the flake is irregular; do not cube the radius ratio. Treat these dimensions as a rough external-envelope constraint, not as the same measurement as Wu’s 1-mm-bead displacement ratio.
- They estimate pericarp ultimate strength around 10 MPa and use a thin-shell pressure-vessel relation to obtain a critical pressure of order 1 MPa for their measured geometry. The strength value is approximate/imported, not a direct tensile test on their hulls.
- Their hot-plate experiment: fracture at 0 ms, starch expansion visible by 6.9 ms, a starch “leg” compressed against the plate at 13.8 ms, and takeoff at 20.7 ms. They explicitly report no rocket effect from vapor ejection.
- The takeoff kinetic energy is about **20 µJ** (microjoules), calculated from measured centre-of-mass velocities and an approximate inertia. It is not 20 mJ. Reported launch velocities were about 0.12 m/s horizontally and 0.39 m/s vertically, with rotation around 120 rad/s. These values are specific to the hot-plate/contact experiment, not a universal free-flight impulse.

**Modeling consequence:** do not automatically launch every popped kernel with a large steam-thrust impulse. If a hot surface is part of the environment, a starch-leg/contact approximation can produce takeoff. Otherwise, preserve the body's pre-pop motion and let gravity and Bullet collisions determine subsequent movement.

## Geometry recommendation for the first 3D popcorn piece

Keep two targets separate:

- **Outer extent:** use Virot & Ponomarenko’s mean radius change (3.1 mm kernel to 6.5 mm flake; about 2.1×) as a rough external-envelope reference.
- **Product/displacement volume:** use Wu & Schwartzberg’s sample-level 1-mm-bead displacement ratios (about 16–25× under their 211°C-air conditions) as a distinct occupied/product-volume reference. Do not turn this directly into a uniform mesh scale.

For Bullet, a single convex hull is a useful fast baseline but fills the gaps between lobes. A compound body made from several convex lobes is the better first candidate if the goal is to preserve the popcorn's open, irregular shape. Validate contact behavior and performance once a real mesh is available.
## What this evidence tells us

- **Moisture basis matters:** dry-basis and wet-basis percentages are not interchangeable. Store moisture consistently as kg water per kg dry solid (dry basis) internally.
- **Pressure definitions matter:** 110–120 psia absolute and 95–105 psi differential are not interchangeable. Rupture responds to the differential load across the pericarp.
- **The pressure range is not a universal constant:** the 1983 135 psia saturated-water estimate, the 1992 pressure measurements, and the 2015 thin-shell estimate are related but not identical. Keep each source's method and assumptions visible.
- **Heating mode matters:** air, oil, and direct surface contact have different heat-transfer histories. Calibrate separate heating responses rather than assuming one universal time constant.
- **Lumped temperature is a first approximation:** Byrd & Perona support Newton heating as a useful kinetic model, and Wu & Schwartzberg measured kernel-centre temperature histories. Direct single-popcorn-kernel conductivity/heat-capacity and mode-specific heat-transfer coefficients remain limited. If a lumped model cannot match the data or gradients matter, upgrade to a 1D radial conduction model.
- **Moisture affects multiple mechanisms:** it affects vapor availability, drying, starch softening, and pericarp softening. It is not just a random “steam amount.”
- **Expansion targets depend on measurement:** Wu’s sample-level 1-mm-bead product-volume ratio (about 16–25× in its 211°C-air sample), Virot’s inferred individual-piece volume ratio (~7.8×) and radius (~2.1×), Tian et al.’s single-kernel popped-volume method, batch bulk expansion (mL/g), and mesh radius/scale are different observables. The studies use different samples and methods; do not force one scalar to represent both occupied volume and outer envelope.

## Implemented single-kernel model v1

The current model tracks:

- `T_core`: effective internal temperature (K)
- `X`: remaining moisture, kg water per kg dry solid (dry basis)
- `pericarp_intact`: rupture/lifecycle flag
- `expansion_progress`: reserved for the post-rupture stage

**Heating:**

\[
\frac{dT}{dt}=\frac{T_{env}-T}{\tau_{heat}}.
\]

The reference case uses `τ = 39.4 s`, fitted to the 14.8% dry-basis row in Wu & Schwartzberg (1992): 200°C air, 25°C initial kernel, mean popping temperature 184.3°C, mean time 95 s. It is an effective calibration parameter, not a measured material constant.

**Moisture:** the model uses an effective exponential loss rate chosen so that about 83% of initial moisture remains after the 95 s reference time (the reported pre-pop loss is about 17%). This gives `k_d = -ln(0.83)/95 s ≈ 0.00196 s⁻¹`. The paper's direct 211°C-air batch measurements instead report linear-regression rates; they are not the same experiment or a fitted exponential law. Our current exponential is a compact 200°C-air approximation.

**Pressure and rupture:** calculate `P_v = P_sat(T) a_w(T,X)` using the 1995 high-temperature popcorn-grits correlation above. The current single-node moisture is used as a proxy for the local pore-surface moisture `X_c`. Rupture occurs when `P_v - P_ambient >= 680 kPa`, a nominal threshold inside the reported 655–724 kPa differential range. The `a_w` fit is based on 125–180°C data; the model extrapolates a few degrees into the measured 182–187°C popping range. The nominal threshold and heating/drying parameters were calibrated to the 14.8% row.

**Comparison:** the runnable `python -m popcorn_orchestra.single_kernel_demo` compares predictions across all five moisture conditions in the 200°C-air table. Predicted mean rupture temperatures and times fall within the reported standard-deviation bands. This is a useful first calibration/comparison, not independent validation: one row sets the reference parameters, and the pressure model uses a small extrapolation.

## Current implementation status

- Implemented: `KernelParameters` and `KernelState` with dry-basis moisture and explicit rupture state.
- Implemented: exact-step lumped Newton heating and effective pre-pop moisture loss in `physics/thermal.py`.
- Implemented: the Schwartzberg et al. (1995) high-temperature water-activity / vapor-pressure correlation in `physics/pressure.py`.
- Implemented: differential-pressure rupture in `physics/model.py`.
- Implemented: `python -m popcorn_orchestra.single_kernel_demo` and `python -m popcorn_orchestra.thermal_demo`.
- Implemented: a separate post-rupture expansion clock and empirical reference geometry/volume functions in physics/expansion.py. This is event timing and reference data only; no visual mesh or collision proxy is transformed yet.
- Not implemented: mesh deformation/transition, popped-piece collision proxy, or Bullet handoff.

## Next research/implementation tasks

- [x] Build and compare the first reduced internal model against all five 200°C-air moisture rows.
- [x] Transcribe the high-temperature water-activity/pressure correlation and implement its first reduced use.
- [x] Add effective pre-pop moisture loss and differential-pressure rupture.
- [x] Resolve the measurement distinction: Wu 1992 is sample-level bead-displacement product volume; Virot 2015 provides approximate single-flake outer dimensions; Tian 2001 measures single-kernel popped volume (full numerical data still to obtain).
- [x] Add the post-rupture expansion clock and keep outer size separate from sample-level product volume.
- [ ] Implement moisture-dependent mesh deformation and collision geometry.
- [ ] Implement the post-pop physical/visual transition and connect it to Bullet.

## Research sources

- Hoseney, Zeleznak & Abdelrahman (1983), *Mechanism of popcorn popping*, DOI: https://doi.org/10.1016/S0733-5210(83)80007-1
- Wu & Schwartzberg (1992), *Popping Behavior and Zein Coating of Popcorn*, Cereal Chemistry 69(5), 567–573: https://www.cerealsgrains.org/publications/cc/backissues/1992/Documents/69_567.pdf
- Wu & Schwartzberg (1994), *Determination of vapor pressure in vapor-induced puffing*, DOI: https://doi.org/10.1002/aic.690400118
- Schwartzberg et al. (1995), *Modelling deformation and flow during vapor-induced puffing*, DOI: https://doi.org/10.1016/0260-8774(94)00015-2
- Byrd & Perona (2005), *Kinetics of Popping of Popcorn*, DOI: https://doi.org/10.1094/CC-82-0053
- Roshdy, Hayakawa & Daun (1984), *Time and temperature parameters of corn popping*, DOI: https://doi.org/10.1111/j.1365-2621.1984.tb12810.x
- Shimoni, Dirks & Labuza (2002), *The Relation Between Final Popped Volume of Popcorn and Thermal–Physical Parameters*, DOI: https://doi.org/10.1006/fstl.2001.0823
- Karababa (2006), *Physical properties of popcorn kernels*, DOI: https://doi.org/10.1016/j.jfoodeng.2004.11.028
- Tian, Buriak & Eckhoff (2001), *Effect of Hybrid and Physical Properties of Individual Popcorn Kernels on Expansion Volume*, DOI: https://doi.org/10.1094/CCHEM.2001.78.5.578
- Virot & Ponomarenko (2015), *Popcorn: critical temperature, jump and sound*, DOI: https://doi.org/10.1098/rsif.2014.1247










