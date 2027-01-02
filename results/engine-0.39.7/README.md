# OptiFEM 0.39.7 numerical baseline

31 December 2026 · macOS arm64 · Python 3.13 · 92 studies passed on 563 levels.
Each level ran in a fresh interpreter with three evaluations, giving 1,689 samples.
See the [study decisions](../../STATUS.md), [numeric records](report.json)
and [level costs](performance.csv). The compact records omit spatial arrays and
summarize the PETSc diagnostics. They preserve the original measurements,
runtime package versions, engine fingerprint and protocol hash. For a full local
dashboard run `make full` in the repository root and open `build/report/index.html`.

## Review these cases first

| Study | Final error | Limit | What to check |
|---|---:|---:|---|
| B01 · partitioned cavity | 4.974% | 5% | Track the five mode frequencies and partition tip under refinement. |
| A16 · Bragg band edge | 1.915% | 2% | Compare Fourier cutoffs and mode identity. |
| P09 · dielectric etalon | 1.805% | 2% | Check port reflectance and axial interface resolution. |

The near-limit display flags cases consuming at least 90% of the declared
error allowance. It changes no tolerance. In X02, the error at the final level
rose from 1.778% to 2.452%. Passing the 7% criterion does not establish a
monotone approach to the Mie reference.

## Where the time went

| Study | Total evaluated seconds | Share | Finest median seconds | Finest peak MiB |
|---|---:|---:|---:|---:|
| P01 · polarization splitting | 141.4 | 37.3% | 18.49 | 1,518 |
| X02 · scattering sphere | 103.0 | 27.2% | 6.14 | 279 |
| P09 · dielectric etalon | 22.1 | 5.8% | 4.04 | 1,101 |

Shares use 379.1 seconds of measured evaluations. Times include reference work
and may include imports and field capture. Peak memory includes the interpreter.
Other tests ran on this host. These observations prioritize profiling and are
unsuitable as timing thresholds.

During X02 profiling at level 9, three native edge solves consumed 18.46 s and
macOS font discovery consumed 13.65 s. The restricted environment could not
write the usual font cache. With one writable cache the first evaluation of
successive isolated workers took 19.61, 6.58 and 6.78 s. All three workers
produced identical observables, references and errors. The Makefile now shares
a cache under build across workers when MPLCONFIGDIR is unset.

## Reproducibility limits

Gmsh's PETSc initialization reported a failed getdomainname system call in the
restricted environment. All 14 affected studies were repeated outside it for
73 levels and 219 evaluations with identical predictions, references and
relative errors, including the imaginary components. There were no diagnostics
in that [independent process run](gmsh-repeat.csv). The repeat uses the same
engine, inputs and reference algorithms.

For X01, X02 and X03, editable checkouts reported these versions at runtime.

| Package | Imported | Distribution metadata |
|---|---|---|
| PyFiberModes | 1.2.0 | 0.8.0 |
| PyMieSim | 7.0.1 | 6.3.7 |
| MomentRT | 0.21.0 | 0.18.1 |

Use the runtime records when investigating those comparisons. Reconcile
the environments and repeat on clean installations before release qualification.
This run does not establish cross-platform performance or experimental accuracy
beyond the specific reported checks.
