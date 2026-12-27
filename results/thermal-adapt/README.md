# Localized heating in a unit cube

TH01 uses conductivity 1 W/(m K) and all walls fixed to the analytical
temperature rise T = s / sqrt(r² + s²) in K, with s = 0.06 m and r the
distance in metres to (0.46, 0.53, 0.52). The resulting heat source
−ΔT = 3s³ / (r² + s²)^(5/2) is positive. This is a manufactured steady
diffusion test of localized heating. It excludes optical propagation.

Start at six subdivisions per axis. Mark 55% of squared residuals and
bisect conformingly up to each uniform cell count (n = 8, 12, 16).
Stop at the budget, a blocked split or 30 rounds. After a pilot exposed cell growth from flips, reserve 1% of the budget for the optimized arm and try one
native optimization pass with constraint and quality checks. Require positive cells,
no duplicates, no anomalous facets, unit volume within 1e-10 and residual
below 1e-8. The primary target is lower relative RMS gradient error than
uniform refinement at the final budget. Report all levels and timings.
Use the four-point degree-two tetrahedral rule to assemble the load and
a separate collapsed tensor Gauss rule for gradient error.

## Measurements

| Cell limit | Method | Cells | Nodes | Rounds | Minimum quality | Gradient error | Seconds |
|---:|---|---:|---:|---:|---:|---:|---:|
| 3,072 | Uniform | 3,072 | 729 | 0 | 0.756 | 54.06% | 0.025 |
| 3,072 | Adaptive | 3,070 | 675 | 10 | 0.200 | 31.88% | 0.257 |
| 3,072 | Adaptive with optimization | 3,048 | 670 | 10 | 0.285 | 31.15% | 0.225 |
| 10,368 | Uniform | 10,368 | 2,197 | 0 | 0.756 | 42.46% | 0.019 |
| 10,368 | Adaptive | 10,366 | 2,005 | 11 | 0.153 | 21.31% | 0.674 |
| 10,368 | Adaptive with optimization | 10,301 | 1,986 | 11 | 0.251 | 20.88% | 0.524 |
| 24,576 | Uniform | 24,576 | 4,913 | 0 | 0.756 | 33.79% | 0.039 |
| 24,576 | Adaptive | 24,573 | 4,574 | 13 | 0.163 | 15.89% | 1.918 |
| 24,576 | Adaptive with optimization | 24,414 | 4,529 | 13 | 0.230 | 15.61% | 2.234 |

All nine [runs](study.json) passed the stated mesh and solve checks.
The smallest adaptive mesh already beat the largest uniform mesh in the
integrated gradient norm. The finest optimized error is still 15.61%.
A design requiring 1% accuracy would need further work. The optimized
arm changes both the pre-optimization budget and the mesh, so the small
difference between adaptive arms cannot be attributed solely to flips.

Seconds are individual shared Cloud wall times including initial generation,
all adaptation steps and solves, excluding the independent audit and
gradient quadrature. Adaptive runs cost more time at every budget.
The integral uses four Gauss points per collapsed coordinate. Increasing
to six changed the three uniform errors by less than 0.05 percentage points.
This test does not establish performance on discontinuous materials,
electromagnetic waves or a commercial solver.

## Reproduction

Use the OptiFEM engine at 27511b6 with Python 3.12 and NumPy. From the
benchmark checkout run

```sh
mkdir -p build
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.thermal_adapt > build/thermal.json
python -m pytest -q tests/test_thermal_adapt.py
```

The test checks the committed archive. Compare the new output separately.
For the quadrature sensitivity test call error(m, solve(m)[0], order=6)
with m = grid(n) for each uniform resolution.
