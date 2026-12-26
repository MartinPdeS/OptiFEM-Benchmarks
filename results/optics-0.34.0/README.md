# Optical accuracy and Maxwell performance

**OptiFEM 0.34.0**　 /　 [Fiber modes](#fiber-modes) · [Sphere scattering](#sphere-scattering) · [Maxwell performance](#maxwell-performance) · [Reproduce](#reproduce)

| Study | Coverage | Key measurement |
|:---|:---|:---|
| SuPyMode | 2 core indices × 5 scales × 2 grids | **2.79 × 10⁻⁵** maximum absolute index difference on the finer grid |
| PyMieSim | 3 spheres × 2 fitted meshes | **0.82–3.63%** scattering difference on the finer meshes |
| Maxwell solver | 3 system sizes × 2 methods | **5.9×** faster overall and **65%** less peak memory with FGMRES at 10,836 unknowns |

These measurements form a separate snapshot from the [qualification suite](../../V1_READINESS.md). Two optical resolutions show sensitivity to the mesh. They cannot establish a convergence rate.

## Fiber modes

The finer grid reduced the worst difference for both core indices. The sign also flipped at every scale. OptiFEM predicted a lower effective index than SuPyMode on the coarse grid and a higher one on the fine grid.

![Two panels of signed effective-index differences for core indices 1.45 and 1.47. Both curves move closer to zero with refinement.](fiber.png)

*Each point represents one independently solved section. A plotted difference of 25 means an index difference of 0.000025. The lines connect sampled scales.*

<details>
<summary><strong>Model, peak differences and mode tracking</strong></summary>

At 1550 nm the step-index fiber has a 4.5 µm core radius and a
cladding index of 1.444. Five independent sections scale the radius
and ±16 µm window together from 100% down to 80% in 5% steps.
Each comparison matches the finite-difference exterior Dirichlet nodes.
OptiFEM assigns each triangle by its centroid. The table shows the
largest absolute effective-index difference across the five sections.

| Core index | FD points per axis | Max. absolute difference | Scale at maximum |
|---|---:|---:|---:|
| 1.45 | 61 | 3.45e-05 | 100% |
| 1.45 | 121 | 1.87e-05 | 80% |
| 1.47 | 61 | 0.000133 | 80% |
| 1.47 | 121 | 2.79e-05 | 80% |

A preliminary five-slice taper run lost the weakly guided branch
(overlap below 0.04). We therefore rebuild each physical section
and use only the first slice. The comparison covers scalar indices only. Taper tracking, vector polarizations and radiation loss remain untested here.

</details>

## Sphere scattering

For the **200 nm radius** sphere, the scattering difference fell from **4.47% to 1.08%**. It increased for the 120 and 300 nm spheres. The radius and material vary together across cases, so compare meshes within each case.

![Scattering differences increase for the smallest and largest spheres. Absorption differences decrease for 200 nm and increase for 300 nm.](sphere.png)

*Spacing refers to the requested bulk mesh spacing. The 120 nm sphere is lossless. Its absorption difference is reported in square metres below because the reference is effectively zero.*

<details>
<summary><strong>Sphere properties, cell counts and cross-section differences</strong></summary>

At 1 µm in vacuum, compare fitted tetrahedra with Mie efficiencies
times geometric area. The 2.16 µm cube includes 480 nm absorbing
layers on each side. The two meshes request 240 and 200 nm bulk
spacing and a particle spacing of radius/3 and radius/4 respectively.
FGMRES uses four workers and a relative residual target of 1e-6.

| Radius (nm) | Index | Cells | Scattering error | Absorption error |
|---:|---|---:|---:|---:|
| 120 | 1.2 | 19932 | 0.46% | 7.85e-32 m² |
| 120 | 1.2 | 25536 | 0.82% | 7.85e-32 m² |
| 200 | 1.5 + 0.05i | 21444 | 4.47% | 2.73% |
| 200 | 1.5 + 0.05i | 28296 | 1.08% | 0.84% |
| 300 | 1.2 + 0.01i | 22536 | 3.33% | 1.79% |
| 300 | 1.2 + 0.01i | 26352 | 3.63% | 2.26% |

Errors are absolute differences divided by the reference magnitude,
except for lossless absorption where the reference is zero to roundoff.
Mesh refinement can increase the discrepancy. Two meshes at fixed layer
thickness cannot establish an error bound. The linear residual measures
the discrete solve alone.

</details>

## Maxwell performance

For 10,836 unknowns, the direct linear solve consumed 98% of wall
time. Flexible GMRES reduced total time by 5.9× and process peak
memory by 65%. Even then the linear solve consumed 81% of elapsed
time. Prioritize solver setup, preconditioning and iteration counts
before optimizing element integration for this case.

![Time and process memory at three system sizes. The widest gap occurs at 10,836 unknowns.](solver.png)

*Bars show median elapsed time and peak resident memory. Labels round to the nearest millisecond or MiB. The table separates local element assembly from the linear solve.*

| Unknowns | Method | Element assembly (ms) | Linear solve (ms) | Total (ms) | Peak RSS (MiB) |
|---:|---|---:|---:|---:|---:|
| 1,206 | LU | 2.2 | 22.9 | 33.6 | 46.1 |
| 1,206 | FGMRES | 2.1 | 14.6 | 24.9 | 44.7 |
| 4,401 | LU | 7.1 | 435.7 | 469.1 | 90.0 |
| 4,401 | FGMRES | 11.6 | 126.4 | 177.6 | 68.6 |
| 10,836 | LU | 17.4 | 4002.4 | 4085.2 | 421.5 |
| 10,836 | FGMRES | 23.1 | 563.9 | 692.4 | 145.8 |

A cube of index 1.2 + 0.02i occupies the middle third of a 2 µm
box along each axis. Vacuum wavelength is 1.5 µm. Each run uses
one worker and 7, 10 or 13 nodes per axis. The script compares
scattering areas between solvers at a relative tolerance of 1e-5.
This tests solver agreement on a shared grid.

Each method and size runs in a fresh macOS ARM64 process. Values
are medians of three profiled calls after one warm-up. Assembly
covers local matrices and loads. Solve includes global system setup.
Total includes geometry processing and optical outputs, excluding
mesh creation. Peak resident memory includes Python, the mesh and
the warm-up. Profiling adds overhead. These figures apply to this
machine and workload only.

## Reproduce

[Optical data](optics.jsonl) · [Solver data](performance.jsonl) · [Reference calculations](../../tools/optical_references.py) · [Profiler](../../tools/optical_performance.py) · [Plotting code](../../tools/optical_figures.py)

From the repository root, use Matplotlib to redraw the archived figures without running a solver.

```sh
python tools/optical_figures.py
```

For new measurements, use the [recorded engine revision](https://github.com/MartinPdeS/OptiFEM/tree/c9a781b81ae40ea9f928f12b388b749ecccd3a5e) with CAD support. The original run used Python 3.13.7, NumPy 2.2.6, PyMieSim 6.3.7 and SuPyMode 2.8.1. The editable engine reported source version 0.34.0 and distribution metadata 0.33.0.dev0. The profiler uses macOS or Linux process accounting.

```sh
mkdir -p build/optics
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python tools/optical_references.py > build/optics/optics.jsonl
python tools/optical_performance.py > build/optics/performance.jsonl
```

The first optical record contains version metadata. Each remaining line represents a section or mesh. The two area arrays list scattering first and absorption second, in m². The solver file stores milliseconds and MiB for each size and method.
