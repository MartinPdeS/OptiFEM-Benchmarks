# Paired development wheels

[Validation checklist](../../STATUS.md) · [Numeric results](report.json) · [Six-project audit](readiness.json) · [Solver checks](../scaling-development.md)

**92 of 92 studies passed** across 276 grid levels with three evaluations per level (828 measurements). A separate one-evaluation run on the same machine produced the same decisions. The checklist uses the three-evaluation run. The report retains individual predictions, references, errors, wall times and peak memory per level. Spatial fields are omitted to keep the numerical record compact.

## Gmsh warning check

Fourteen Gmsh studies logged PETSc hostname initialization errors in the restricted environment. The original report preserves these diagnostics with build home paths redacted. A [second run with host access](host-rerun.json) produced no such warnings. All 126 predictions and errors across 42 levels matched exactly. These repeats are outside the 828 evaluations above.

## Interpretation

The study count includes 18 material interpolation holdouts and three comparisons with device measurements. B01 and X11 share a geometry. B01 passed by less than 0.03 percentage points. For a comparison of the five frequencies, see the [cavity study](../../README.rst#partitioned-cavity).

The six-project development audit checked dependency versions, embedded source hashes, protocol and engine fingerprints, completeness of all samples and recomputed errors. It ran without the candidate flag. The engine and Studio contained local changes at build time. Their version labels and base commits alone do not identify the wheels. This run establishes local development evidence only. Independent replication from tagged releases remains open.

The local machine was running other jobs. Use the timings for diagnostics only. See the [isolated optical profiles](../optics-0.34.0/README.md#maxwell-performance) for time and memory comparisons.

## Repeat the protocol

With the matching engine and Studio installed alongside the comparison dependencies, run from the benchmark checkout in the six-repository workspace.

```sh
python -m optifem_benchmarks --all --repeats 3 --output build/repeat
python -m tools.qualify build/repeat/report.json
```

The first command writes an offline report and validation list. The second requires the sibling source repositories and checks installed package versions. The SHA-256 digests below identify the two locally built wheels. No wheels were released.

```text
f75a9501777fbcc19e2800823e3c520dcc0b8df349cb9f9a667b4268b93f557e  optifem-0.34.0-cp313-cp313-macosx_15_0_arm64.whl
ca0b44de92e7597b1fb117d2d9ab416e8f761d551ea213309db3ffa37e342659  optifem_studio-0.28.0-py3-none-any.whl
```
