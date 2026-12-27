# HB01 · scalar hybrid diffusion on available backends

## Qualification protocol

Use the [heated unit cube](../hybrid/README.md) with 4, 8 and 16 intervals
per axis. The mesh contains hexes, pyramids, tetrahedra and prisms. Thermal
conductivity is 1 W/(m K), heat generation is 2 W/m³, the z end faces
are fixed at zero temperature rise and the sides are insulated. The exact
temperature rise is z(1−z) K and each end removes 1 W.

Before measuring, require strictly decreasing maximum nodal error and a
finest error ≤ 0.001 K. On every grid require positive cell measures,
relative volume error ≤ 1e-10 and the limits below on every measured solve.
Field differences use the CPU float64 hybrid solve at tolerance 1e-12.

| Precision | CG relative tolerance | Relative residual limit | Max field difference (K) | Each end heat error (W) |
|---|---:|---:|---:|---:|
| float64 | 1e-10 | 1e-9 | 1e-8 | 1e-8 |
| mixed | 1e-10 | 1e-9 | 1e-8 | 1e-8 |
| float32 | 1e-4 | 2e-4 | 1e-4 | 1e-3 |

Explicitly request CPU, CUDA or Metal only after the engine runtime probe.
Never substitute CPU for an unavailable accelerator. Metal float64 is
unsupported by the engine. A missing backend is untested. An attempted
solve that raises or misses its limits fails the corresponding profile.

## Recorded run

OptiFEM returned only CPU from `available_backends()`. All three CPU
profiles passed. Five GPU profiles were unavailable and Metal float64 was
unsupported. GPU accuracy and performance remain unmeasured.

| CPU precision | n | Median solve ms | Iterations | Max residual | Max error K | Max difference K | Max heat error W |
|---|---:|---:|---:|---:|---:|---:|---:|
| float64 | 4 | 0.048 | 19 | 2.62e-11 | 0.0085 | 1.55e-12 | 1.47e-14 |
| float64 | 8 | 0.482 | 36 | 4.88e-11 | 0.00218 | 3.11e-12 | 9.08e-14 |
| float64 | 16 | 5.748 | 66 | 9.91e-11 | 0.00055 | 6.63e-12 | 9.11e-13 |
| mixed | 4 | 2.591 | 35 | 2.71e-13 | 0.0085 | 9.66e-14 | 1.26e-13 |
| mixed | 8 | 5.891 | 61 | 3.76e-13 | 0.00218 | 5.04e-14 | 6.27e-14 |
| mixed | 16 | 57.436 | 115 | 3.11e-13 | 0.00055 | 4.17e-14 | 6.84e-14 |
| float32 | 4 | 0.797 | 10 | 2.6e-05 | 0.0085 | 3.93e-06 | 1.92e-08 |
| float32 | 8 | 1.571 | 17 | 8.06e-05 | 0.00218 | 7.41e-06 | 3.4e-06 |
| float32 | 16 | 18.032 | 32 | 6.88e-05 | 0.000549 | 2.54e-06 | 3.28e-06 |

Each system uses the engine's hybrid assembly on CPU. Eliminate zero
Dirichlet rows and columns through the public sparse export and factorize
the reduced system with Jacobi-preconditioned CG. Check the returned
solver backend and precision against the explicit request. After one
warm-up, run three solves of the same load on the prepared solver. Wall
time covers each public solve through return of the field to the host.
It excludes assembly, preparation and independent checks. Iterations and
errors are maxima over the three draws. [Raw draws](run.json) include
setup times, the detected backend list and the machine environment.

Reconstruct the full potential and recompute the residual on the host
using the original operator. Report the free-node residual norm divided
by the free-node load norm. End heat extraction uses the negative sum of
the constrained residuals. The field comparison uses a separate call to
the engine's high-level hybrid solve. The analytical solution supplies
an independent accuracy check. The finest grid has 4,591 unknowns, so
these measurements do not establish large-system throughput or a
GPU crossover point. CPU float64 uses native CG. Mixed and float32
follow the engine's array backend and correction strategy.

## Commercial evidence

**Inconclusive.** No COMSOL or Ansys executable was found on the Cloud
machine's PATH or in the inspected /opt installation directory. The only
MPHTXT files found in the workspace were hand-written parser tests.
No matched commercial model or exported solution was available. A valid
comparison needs the same cube, heat source, boundary data, geometry,
element orders, solver tolerances and independently exported temperatures
and integrated end reactions with units and product version.
The [MPHTXT reader](../../COMSOL_MESH.md) covers simplex grids only.
It cannot establish hybrid-element or commercial solver parity.

## Reproduce

Use the engine revision from the archive and the runner committed with
these measurements. The recorded benchmark hash is the development base.
Run from the benchmark root with the usual test dependencies.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.hybrid_backends --output build/hybrid-backends.json
python -m pytest -q tests/test_hybrid_backends.py
```

For accelerator qualification, run the same command with `--require-gpu`
in an existing OptiFEM environment with a usable CUDA or Metal runtime.
The flag returns 2 if neither accelerator is available. Failed measured
profiles return 1, with details saved in the report. The regular CPU-only
run may exit successfully while unavailable GPU profiles remain untested.
