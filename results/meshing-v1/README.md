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

## Archive

Each JSON includes hardware and software metadata, all three timing samples and
the scientific checks. Regenerate the [paired report](STATUS.md) with

```sh
python -m tools.mesh_comparison results/meshing-v1/baseline.json results/meshing-v1/candidate.json > build/STATUS.md
```

Source data · [Baseline](baseline.json) · [Candidate](candidate.json)

## Why can a finer background grid make the sphere worse?

On the baseline engine, the relative error in sphere volume rose from 1.087%
to 1.848% when n went from 8 to 12, even as the nodal RMS error fell. The
automatic local target is one quarter of the sphere radius (0.06 m), independent
of these background steps. Longest-edge bisection changes the attained spacing
in discrete steps. With n = 8 the fitted surface had 1,780 triangles and a
median edge of 0.0304 m. With n = 12 it had only 1,072 triangles and a median
edge of 0.0397 m.

A separate [sizing sensitivity study](spacing.csv) used the same baseline
engine and repeated the geometry audit with an explicit 0.04 m interface
target. At n = 12 the median edge fell to 0.0198 m and the volume error to
0.446%, at a cost of 59,173 cells instead of 32,989. This study changes one
input and does not change the acceptance criteria. For a convergence study,
refine interface spacing alongside the background and measure the actual
boundary error at each level.

```sh
python -m tools.sphere_spacing > build/spacing.csv
```

## Additional regression coverage

The focused tests also rebuild and refine a translated two-material sample at
length scales of 1 nm, 1 µm and 1 m. Seeds 175 and 521 set the box dimensions,
offset and thickness of a planar film. The checks require deterministic
coordinates and connectivity on rebuild, positive unsigned measures and
agreement with the exact film and domain volumes to 1e-11 relative tolerance
with zero absolute slack. These tests are separate from the 20 archived gates.

## Reading the comparison

The candidate removes the two winding failures. The baseline had no zero-volume
cells. Negative signs here reflect the local vertex ordering of affine
tetrahedra. The measured nodal RMS values agree to the precision shown, as
expected for a consistent permutation of local degrees of freedom. These
checks do not rule out arbitrary intersections or establish validity of
curved elements.

Wall time varied substantially on the shared four-CPU quota. Both the
unchanged NumPy audit and the M03 solve became slower in the second run.
A controlled benchmark on an idle machine is needed to quantify the cost
of the added checks. The archived results make no performance claim.

## Interleaved generation timing

The [additional timing run](interleaved.csv) alternates two isolated Python
processes on the same host. Each loads a separate checkout and runs one
mesh generation call at a time, using the finest level and one thread.
The starting revision alternates each round. Discard two warm-up rounds,
then measure eight rounds per revision. The timers cover generation only,
excluding process startup, model setup, audit, solve and mesh destruction.
Process CPU time excludes time waiting to be scheduled. It remains sensitive
to contention for shared memory and caches.

| Case | CPU ms before | CPU ms after | Wall ms before | Wall ms after |
|---|---:|---:|---:|---:|
| M01 | 12.73 [5.49, 25.09] | 12.06 [8.92, 14.38] | 40.85 [22.39, 104.20] | 37.67 [21.76, 59.93] |
| M02 | 19.81 [13.38, 26.36] | 17.16 [13.75, 23.79] | 87.50 [48.95, 99.99] | 53.30 [28.49, 94.27] |
| M03 | 171.28 [142.40, 220.46] | 160.62 [104.36, 195.58] | 492.55 [410.10, 716.59] | 626.21 [298.55, 846.82] |

Entries are medians [minimum, maximum]. All ranges overlap. The sphere
shows lower median CPU time but higher median wall time in this sample.
These measurements preserve the original three-draw study separately.

Build the native extension in each matching checkout, then run

```sh
python -m tools.mesh_timing /path/to/e863072 /path/to/f950ee4 > build/interleaved.csv
```

## Cost of checking intersections

This separate experiment measures the new strict validator before and
after projection filtering. It excludes mesh construction. The original
public release had no equivalent global check. Both versions perform
intersection and orientation checks and require unit total measure.
The cases use a 32 × 32 square grid and a 5 × 5 × 5 cube grid. Each
measurement includes building the facet and geometric search tables.
Two warmups precede eight alternating single-thread measurements per version.

| Cells | Median CPU ms before | After | Ratio | Median wall ms before | After |
|---|---:|---:|---:|---:|---:|
| 2,048 triangles | 364.78 | 70.15 | 5.20× | 491.39 | 91.98 |
| 750 tetrahedra | 2,863.29 | 244.85 | 11.69× | 4,772.71 | 337.22 |

[Raw samples](validation.csv) on the same shared Linux host. The optimization
uses exact coordinate and diagonal projections. Structured grids benefit
especially because many cell pairs only touch a grid plane. Results may
differ for rotated, unstructured or highly anisotropic meshes.

## Fixed-background sphere study

On engine 1bfbb8f the background spacing stays at 1/12 m while
the interface target changes. This isolates geometric sensitivity.
The target at 0.013 m meets the exploratory 0.1% volume objective on
this sphere. It costs about 7.8 times as many tetrahedra as 0.06 m.

| Target (m) | Tetrahedra | Volume error | Largest centroid deviation (m) | Minimum quality |
|---|---:|---:|---:|---:|
| 0.060 | 32,989 | 1.8481% | 0.0042704 | 0.2025 |
| 0.040 | 59,173 | 0.4463% | 0.0010227 | 0.1999 |
| 0.025 | 82,186 | 0.2727% | 0.0006131 | 0.1866 |
| 0.018 | 165,797 | 0.1096% | 0.0002560 | 0.2011 |
| 0.013 | 256,572 | 0.0685% | 0.0001536 | 0.1855 |

[All five meshes](sphere-convergence.csv) passed the independent signed
volume, duplicate, facet incidence and unit-domain checks. No solve or
all-pairs intersection certification was performed on this series.

Run from the benchmark root after building both engine checkouts. Use
1bfbb8f in the active Python environment for the sphere series.

```sh
mkdir -p build
python -m tools.mesh_timing --validation /path/to/4c8e069 /path/to/1bfbb8f > build/validation.csv
python -m tools.sphere_convergence > build/sphere-convergence.csv
```

## Native stage profile and final rerun

The [verification rerun](verified.json) at 2e7081f reproduced all 12
scientific rows from f950ee4, excluding elapsed times and process memory.
The original paired study records one end-to-end mesh timer. To separate
fitting costs, a [supplemental profile](native-stages.csv) inserts
steady-clock readings into a temporary copy of the C++ sample mesher.
It compiles the meshing translation units with GCC 14.2.0, C++17 and
-O3, using the engine's bundled Eigen headers. No installed source changes.

M03 wall medians in ms, one worker, five measurements after one warm-up
per level. The fit stage includes projection, edge cuts and classification.
Export includes space construction, local element matrices and boundary
extraction. The partition stage includes material presence checks in the
candidate. Optimization passes are zero here. The paired study measures
a separate optimization pass. These sequential runs shared CPUs with other
jobs, so differences between revisions cannot isolate code effects.

| Revision | n | Grid | Local refinement | Fit and label | Partition | Export and assembly |
|---|---:|---:|---:|---:|---:|---:|
| e863072 | 4 | 0.0159 | 46.92 | 9.42 | 0.0015 | 183.18 |
| e863072 | 6 | 0.0178 | 14.76 | 2.27 | 0.0011 | 22.86 |
| e863072 | 8 | 0.0405 | 23.90 | 3.05 | 0.0014 | 57.63 |
| e863072 | 12 | 0.1036 | 21.35 | 2.29 | 0.0013 | 43.17 |
| 2e7081f | 4 | 0.0150 | 21.73 | 9.42 | 0.0535 | 39.38 |
| 2e7081f | 6 | 0.0247 | 21.04 | 3.45 | 0.0466 | 56.97 |
| 2e7081f | 8 | 0.0432 | 27.23 | 3.65 | 0.0756 | 69.83 |
| 2e7081f | 12 | 0.1438 | 34.85 | 4.09 | 0.1016 | 66.27 |

Use trusted, clean engine checkouts containing the indicated commits.
The profiling script checks for the expected timing boundaries.

```sh
python -m tools.profile_sample /path/to/e863072 /path/to/2e7081f > build/native-stages.csv
```
