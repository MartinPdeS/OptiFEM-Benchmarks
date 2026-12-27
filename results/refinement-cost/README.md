# TH02 · Predicting adaptive refinement costs

Use the TH01 localized source, P1 solve and adaptive arm at the three
original budgets. Compare engine 49a2df4 with dabddaf. Rotate the first
engine for each consecutive pair over four repeats. Require identical
coordinates and connectivity, gradient error within 1e-12 absolute,
residual below 1e-8, no nonpositive cells or unexpected free interior
facets and no returned budget violations. Count calls to FunctionSpace.refine
including rejected trials. The candidate must use one per accepted round.
Measure total generation, solve and adaptation wall time excluding startup,
final audit and quadrature. No timing threshold on this shared machine.

## Results

The [24 draws](run.json) used a shared Cloud host with concurrent builds
and tests. Aggregate by median across four draws per arm. Individual
timings vary widely. Construction counts and numerical outputs were stable.

| Limit | Previous builds | Planned builds | Largest previous trial | Largest planned mesh | Previous median (s) | Planned median (s) | Gradient error, both |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 3,072 | 39 | 10 | 4,925 | 3,070 | 1.210 | 0.409 | 31.88% |
| 10,368 | 34 | 11 | 17,864 | 10,366 | 1.605 | 0.740 | 21.31% |
| 24,576 | 39 | 13 | 41,968 | 24,573 | 6.623 | 1.764 | 15.89% |

The checks passed. The previous binary search built and discarded
over-budget trials. The planner did one build per accepted step. Digests
of final point and connectivity bytes matched at each level. The change
reduces redundant work without changing the estimator, solve or marking.
These times support no universal speedup claim. The study covers the
adaptive arm only. For uniform and optimized results see [TH01](../thermal-adapt/README.md).

## Reproduce

Build the two engine revisions in separate directories with the same
compiler, flags and Python environment. Each root must contain its
OptiFEM package with the corresponding compiled extension. Run from
the benchmark checkout with both paths supplied.

```sh
mkdir -p build
python -m tools.refinement_cost --baseline /path/to/49a2df4 --candidate /path/to/dabddaf > build/cost.json
python -m pytest -q tests/test_refinement_cost.py
```

The test checks the archived draws. Compare new timings separately.
The node limit was added after this paired study. Its independent tests
compare prefix predictions with every trial on small 2D and 3D meshes.
