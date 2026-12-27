# Physical convergence and CAD follow-ups

## Annular resonance

[All 144 cases](rings.json) use a closed scalar Dirichlet annulus. The
quadratic radial FEM solver was asked for two successive wavelength
changes ≤ 0.01 nm with overlap and residual checks. The fixed matrix
crosses inner radii 2.5, 4.5 and 9 µm, widths 0.35, 1 and 2 µm, azimuthal
orders 8, 24, 40 and 64, uniform indices 1.45 and 2.1, and radial orders
1 and 2. The reference independently brackets successive positive roots of

    J_m(ka) Y_m(kb) − Y_m(ka) J_m(kb) = 0

using SciPy Bessel functions and Brent's method, then uses λ = 2πn/k.
The Rayleigh quotient bounds kb from below by m.

* 142/144 passed on the primary run (98.61%). The largest accepted error
  was 0.00004249 nm. Zero accepted values missed the target.
* The two unresolved branches had order 64, radial order 2, inner radius
  2.5 µm and width 2 µm. Their errors reached 0.717 nm despite very small
  algebraic residuals. The separate follow-up started from eight intervals
  instead of four. Both passed at 257 nodes with errors below 0.000019 nm.
  Run times in these two records include the retry.

This tests discretization and branch tracking on a separable problem.
The rows share a model family. They do not measure open resonator loss,
vector fields, fabrication uncertainty or agreement with a commercial solver.

## Nonmatching optical and thermal meshes

[Eight solves](absorption.json) use independent linear triangle and
tetrahedron grids on a unit square and cube. The field (x+i, ix) gives
a heat density of 6 + 12x² with loss coefficient 6. Unit conductivity,
zero temperature rise on x=0 and insulation elsewhere give the exact
rise 10x − 3x² − x⁴. Its peak is 6 K. Total power is 10 W in 3D or
10 W/m in 2D and the first x moment is 6 in corresponding units.

Power, moments and the fixed-end reaction matched to relative tolerance
1e-10. Maximum nodal errors fell from 0.09073 to 0.00350 K in 2D and
from 0.30029 to 0.05895 K in 3D. A conservative transfer alone cannot
guarantee accurate local temperatures.

## Follow-ups to IC01

Keep the [original outcomes](../industrial-cad/README.md) unchanged.
The following experiments use outcomes to choose cases and larger budgets.

* [Curvature retries](fit.json) repeated the three geometric misses with
  unchanged tolerances and up to four passes using measured errors.
  Pump_Nut passed at 60 segments and 84,103 cells. Its minimum mean
  ratio was 0.00142, so poor elements still warrant review. The screw
  passed at 30 segments and 4,828 cells. Pump_TopCover was stopped after
  approximately 275 seconds without a result. The replay script applies
  a 270-second per-file timeout in isolated workers.
* [Spline pole checks](poles.json) used a 90-second limit. Top now passes
  import with 324 faces but timed out during meshing. Motor-c reached
  an overlap rejection. Bottom and CrankArm retained ambiguous edge
  rejections. Axis_of_bearing now reports an actionable CAD reader failure.
  No new full passes are claimed from these five checks.

## Reproduction

Run from the repository root with the development engine containing
commits a3c2652, 343992f and 5bec65b, SciPy and the optional CAD extra.
For the last two commands install the same OCCT data as IC01.
The original curvature retries started on the pre-spline engine.
The machine was shared. Timings are descriptive only.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m tools.physics_goals
python -m tools.absorption_goal
python -m tools.fit_followup
python -m tools.industrial_cad /usr/share/opencascade/data/occ/{Top,Motor-c,Bottom,CrankArm,Axis_of_bearing}.brep --jobs 2 --timeout 90 --output results/physics-goals/poles.json
~~~
