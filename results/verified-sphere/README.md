# Separated conducting sphere

Protocol 1 uses the M03 geometry at n = 4, 6, 8 and 12. Before inspecting
the physical observable, require a relative sphere volume error ≤ 0.1%,
a maximum radial deviation ≤ 0.0003 m over the fitted surface, positive
winding, no duplicate elements or anomalous facet counts, and relative
algebraic residual ≤ 1e-8. Limit each pass to 350,000 tetrahedra. Compare
with the same base spacing without measured refinement.

For steady conduction, the sphere has conductivity 5 W/(m K) and the
surrounding cube 1 W/(m K). Impose the exact temperature perturbation on
the cube walls. With x measured from the sphere center in metres, r the
distance to the center and a the sphere radius, the analytical field is

* Inside, T = (3/7)x.
* Outside, T = x [1 − (4/7)(a/r)³].

The imposed background gradient is 1 K/m. The expressions are harmonic
and agree in value and normal heat flux at r = a. The observable is the
volume-weighted mean x derivative inside the insert, exactly 3/7 K/m.
Report relative error for both meshes. The physical objective is smaller
error than the original mesh at each n and less than 1% at n = 12.
No direct comparison with another product is implied.

## Results

These [measurements](study.json) were made with the same OptiFEM build
(77f4b67, Python 3.12.14, GCC 14.2.0, Linux x86-64) using the original
Sample.mesh path and the optional fitted_sphere_mesh path. Each verified
mesh took three generation passes. Both field solves use linear tetrahedra
and Jacobi-preconditioned conjugate gradients with relative tolerance 1e-10.

| n | Original cells | Verified cells | Original volume error | Verified volume error | Max deviation (mm) | Original gradient error | Verified gradient error |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 21,645 | 257,335 | 1.087% | 0.0625% | 0.1454 | 1.982% | 1.605% |
| 6 | 16,967 | 240,562 | 1.848% | 0.0685% | 0.1732 | 2.000% | 1.265% |
| 8 | 28,579 | 264,151 | 1.087% | 0.0625% | 0.1454 | 1.502% | 1.134% |
| 12 | 32,989 | 256,572 | 1.848% | 0.0685% | 0.1732 | 1.583% | 0.846% |

All 20 checks passed. At n = 12 the improvement cost about 7.8 times
as many tetrahedra. Even the verified geometry errors vary with the
background grid. Every result stayed within its specified geometry limits.
Only the finest verified grid reached 1% gradient accuracy. The audit
independently computes signed tetrahedral volumes, incidence and quality.
The full-face distance comes from the engine's projection and edge check.
This study does not measure COMSOL performance. See the separate
[reference export protocol](../../COMSOL_MESH.md).

## Reproduce

Install the engine revision above in an environment with the benchmark
dependencies. From the benchmark repository run

```sh
mkdir -p build
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.verified_sphere > build/study.json
python -m pytest -q tests/test_verified_sphere.py
```

## Comparable cell and node budgets

As a follow-up, bracket the n = 12 fitted result with the two adjacent
ordinary resolutions selected by mesh counts alone. Each has within 6%
of the fitted node and element counts. This controls approximate mesh
size. The distribution of cells, the number of fixed boundary values
and the total generation work differ.

| Method | Nodes | Cells | Volume error | Gradient error | Quality p5 | Median generation (s) |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary n = 34 | 44,250 | 242,888 | 0.5581% | 0.641% | 0.756 | 0.636 |
| Fitted n = 12 | 46,728 | 256,572 | 0.0685% | 0.846% | 0.452 | 3.333 |
| Ordinary n = 35 | 48,117 | 264,758 | 0.5277% | 0.597% | 0.756 | 0.316 |

Only the fitted mesh meets the volume requirement. Both ordinary grids
give a smaller error in the mean internal gradient and a higher fifth
percentile element quality. Use fitting when interface fidelity matters.
For field accuracy, test background refinement independently. The next
experiment should allocate cells using both geometry and field error.

[Raw results](budget.json) include three wall-clock measurements per
configuration in rotated order on a shared Cloud host. These cover the
entire generation call including every fitting pass. They exclude the
separate audit and solve, run once per configuration. Timing varies
substantially. Reproduce in the same environment with

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.sphere_budget > build/budget.json
```
