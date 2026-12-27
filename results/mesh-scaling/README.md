# Directional refinement performance and electrical accuracy

## Same output, lower cost

The Scientific-Mesh fixed-metric comparison uses the unit cube divided at
x = 0.5 m. Six positively oriented tetrahedra tile each voxel. The left
region has a strong metric direction along (1, −1, 0). The right region
is coarser. Run three rounds of the existing adapt method with a tenfold
cell cap. These results measure fixed tensor refinement, separate from the
new callback that evaluates a spatially varying field.

| Input cells | Output cells | Prior time (s) | New time (s) | Prior peak (MB) | New peak (MB) |
|---:|---:|---:|---:|---:|---:|
| 24,576 | 83,200 | 0.480 | 0.156 | 63.1 | 48.7 |
| 196,608 | 660,480 | 3.648 | 1.359 | 301.1 | 177.2 |
| 663,552 | 2,223,360 | 16.776 | 4.519 | 986.6 | 507.3 |

These are medians of three fresh Linux processes per arm, alternating
which arm ran first. Seconds cover adaptation only. Peak RSS includes
the interpreter, input tensors, cube construction and refinement through
the end of adaptation, before the final audit. MB uses decimal units.
The largest case used about 228 peak bytes per output cell, above 200.
The shared Cloud host also ran other tasks. These timings are descriptive.

All six SHA-256 digests per size agreed over the ordered node coordinates,
connectivity, material labels and original-cell parent map. Every signed
volume was positive. Each region measured 0.5 m³ within 10⁻¹⁰ m³.
The study does not check all nonlocal intersections. The two measured
model files are Scientific-Mesh 9f47aff and 3619d02.
See [all draws](measurements.jsonl).

## Harmonic field on a tilted axis

Use an unstructured Gmsh 4.15.2 unit cube, conductivity 1 S/m and exact
Dirichlet data on all six faces. With d = x − y and t = z − 0.5,
the potential is d³ − 6dt² V. Its Laplacian vanishes and integrating
the squared gradient gives 3.1 W. A test independently checks the
reference by tensor-product Gauss quadrature. Both arms use the same
OptiFEM P1 solver. On each result the benchmark independently reconstructs
the cell gradients from the nodal voltages and verifies the reported
power and signed tetrahedron volumes.

The uniform arm sets equal minimum and maximum Gmsh sizes in metres.
The metric arm starts afresh from the 0.32 m Gmsh mesh and uses the
exact spatial Hessian for refinement. Its levels are interpolation
targets in volts, with a 0.5 m maximum spacing. This arm has advance
knowledge of the analytical field. Both use a trusted cube, without
exhaustive intersection testing. Centroid RMS is volume weighted and
sampled once per cell. See [field results](field.jsonl).

| Arm | Level | Cells | Interior nodes | Power error | RMS (V) | Min mean ratio |
|---|---:|---:|---:|---:|---:|---:|
| Uniform | 0.32 | 386 | 9 | 17.053% | 0.026724 | 0.4181 |
| Uniform | 0.20 | 734 | 35 | 9.784% | 0.015734 | 0.3957 |
| Uniform | 0.125 | 2,783 | 232 | 5.275% | 0.007363 | 0.3954 |
| Uniform | 0.08 | 10,427 | 1,105 | 2.120% | 0.003250 | 0.3858 |
| Metric | 0.18 | 579 | 53 | 7.469% | 0.021322 | 0.3584 |
| Metric | 0.09 | 1,668 | 217 | 5.436% | 0.011665 | 0.2835 |
| Metric | 0.045 | 4,687 | 675 | 2.153% | 0.005824 | 0.1756 |
| Metric | 0.0225 | 11,112 | 1,719 | 1.294% | 0.003175 | 0.1068 |

The finest metric run improved power error with 6.6% more cells and
56% more interior unknowns. It had a lower minimum shape ratio and
cost more to mesh. At 4,687 cells the metric power error nearly matched
the finest uniform run but the RMS voltage error remained higher.
These examples do not establish superiority at equal cost. Direct
commercial comparisons remain pending licensed software and models.

## Reproduction

Run from the benchmark root with the updated local OptiFEM and Gmsh.
The two Scientific-Mesh revisions must be present in the sibling checkout.

```sh
mkdir -p build
git -C ../Scientific-Mesh show 9f47aff:scientific_mesh/model.py >build/old.py
git -C ../Scientific-Mesh show 3619d02:scientific_mesh/model.py >build/new.py
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m tools.mesh_scaling build/old.py build/new.py >build/scaling.jsonl
python -m tools.tilted_field >build/field.jsonl
python -m pytest -q tests/test_mesh_scaling.py
```
