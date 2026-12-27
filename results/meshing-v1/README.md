# Mesh study M01–M03 · Protocol 1

These thresholds apply to the finest grid and were set before running the study.
At every level require zero nonpositive signed determinants, no duplicate elements,
no facet with more than two owners, no interior free facets, and absolute area or
volume error ≤ 1e-10 in SI units. Also check that all exposed facets lie on the
unit box and that refinement and optimization preserve total measure and labels'
integrated measure within 1e-10. Mixed winding is a strict orientation failure
even if the engine integrates absolute measures.

| ID | Domain (m) | Subdivisions per axis | Finest geometry target |
|---|---|---|---|
| M01 | Unit square | 8, 16, 32, 64 | Area 1 m² |
| M02 | Unit cube | 4, 6, 8, 12 | Volume 1 m³ |
| M03 | Unit cube with sphere at (0.46, 0.53, 0.52), radius 0.24 m | 4, 6, 8, 12 | Relative sphere volume error ≤ 5% and maximum radial deviation at interface triangle centroids ≤ 0.012 m |

For M03 compare with 4πr³/3. Centroid sampling does not bound the continuous
surface error. Use independent determinants and facet ownership from connectivity.
Mean ratio is 4√3 A/Σℓ² for triangles and 12(3V)^(2/3)/Σℓ² for tetrahedra,
using unsigned measures and all edges. Record minimum, p1, p5 and median.
No isotropic quality cutoff is imposed.

Solve a manufactured screened diffusion problem on each original mesh using
linear elements, unit diffusion (m²/s), unit reaction (1/s), insulated walls
and nodally interpolated source (π²+1)cos(πx) K/s, with x in metres. The
exact field is cos(πx) K. Both materials are identical to isolate geometric
effects on discretization. Require relative nodal RMS error ≤ 3% at the finest
level and a reduction over the coarsest grid. Expect approximately second order
for smooth fields on regular grids. Nodal RMS is sensitive to clustering and is
not the continuous L² error.

## Timing protocol

Use the same engine build flags on one machine. Each case and level gets a fresh
Python process with OpenMP, MKL and OpenBLAS limited to one thread. Keep three
draws including the first. Record whether all non-timing metrics repeat exactly.
JSON timings are wall seconds. RSS is the process high-water mark including
imports, derived meshes, audit and solve on Linux and macOS. Other platforms
report null. Each original vertex contributes one scalar degree of freedom.

* Geometry setup constructs dimensions and the sample. Mesh generation includes
  element matrices, boundary extraction and (M03) native fitting. The public
  API does not expose a separate timer for fitting. The M03–M02 difference
  includes extra cells, classification, local sizing and fitting.
* Refinement bisects all cells whose centroid has x < 0.25 m. One optimization
  pass starts from the original mesh independently. Transfer checks integrated
  material measures before and after each operation.
* Assembly builds stiffness, mass, their sum and the load vector. Solve includes
  sparse LU factorization and substitution. Timing comparisons are descriptive
  on a shared host. They are unsuitable for claims of production speedups.

## Reproduce

From this repository root with the desired engine revision installed and its
build compiler on PATH, run

```sh
python -m optifem_benchmarks.meshing --compiler g++ --output build/meshing.json
python -m pytest -q tests/test_meshing.py
```

The runner writes failed scientific checks alongside passing checks for review.
For source provenance use an editable engine built from a clean Git checkout.
