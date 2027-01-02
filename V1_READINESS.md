# OptiFEM v1 acceptance record

For the newer 92-study run see the [0.39.7 baseline](results/engine-0.39.7/README.md). The historical record below retains its original protocol.

Development audit, 26 December 2026. **Decision — continue qualification.**
The [validation report](VALIDATION.md) summarizes 90 passing cases across
266 grid levels and 798 evaluations. The [release rehearsal](LAUNCH.md)
covers independent trials, demonstration and archival review.

A green numerical suite alone cannot authorize a stable release. The evidence below
comes from local development builds. A version label alone cannot reproduce those builds.

## Compatibility and distribution

| Repository | Baseline | Role and local evidence | Remaining gate |
|---|---|---|---|
| Scientific-CAD | 0.5.0 | 14 tests, native import, STEP fixtures | Test face identity after topology changes on third-party files |
| Scientific-Mesh | 0.6.0 | 21 tests, pinned planar and tetrahedral sources | Stress thin gaps, high curvature and invalid regions under sanitizers |
| Scientific-Renderer | 0.4.0 | 2 Python tests, frontend checks and source hashes | Test integrated and discrete GPUs on real hardware |
| Scientific-Studio | 0.3.0 | 2 Python tests, frontend checks and source hashes | Test keyboard navigation and non-English locales on supported browsers |
| OptiFEM | 0.33.0.dev0 | 501 tests including API and stress checks | Test the tagged build on the platform matrix |
| OptiFEM-Studio | 0.27.0.dev0 | 132 tests and 40 Chromium workflows | Validate clean installations on the platform matrix |

The four shared projects are embedded source snapshots. Updating a package installed
into Python does not update those snapshots. The released Studio 0.27.0 source specifies
`OptiFEM>=0.33.0,<0.34`. The table records the development builds used for
the audit. The six projects version independently.

- [x] Build six wheels and import from an isolated target outside the source trees.
  The clean macOS ARM64 run used Python 3.13.7, fresh dependencies including
  NumPy 2.5.5 and isolated execution with site initialization disabled.
  The installed packages loaded Studio assets and the archive contract, solved
  heat transfer and reproduced the etalon with direct LU without SciPy.
- [x] Run each repository's check and documentation targets on this host.
- [ ] Rebuild from clean commits on Linux, macOS and Windows under Python
  3.12, 3.13 and 3.14. Repeat frontend checks on Node 22. Local Node was 23.10.
- [ ] Test package upgrades while keeping older project files untouched. Record the exact package lock, commit IDs and CI run URLs.
- [ ] Rehearse a rollback including a saved project and a retained reference.

## Reproduce the development checks

Use sibling directories matching the table and OptiFEM-Benchmarks, with the
development checkouts installed, benchmark extras and frontend dependencies.
Run `make check` and `make docs` in each software checkout, and both `make browser` and `make catalog`
in Studio. Then run these commands from OptiFEM-Benchmarks.

```sh
make check
python -m optifem_benchmarks --all --repeats 3 --output build/report
python -m tools.qualify build/report/report.json
python tools/check_gallery.py
```

The audit compares declared and installed versions, the Studio engine dependency,
source snapshots, the installed engine content digest and the benchmark protocol.
It checks each expected study, its actual levels, timings, peak memory and recorded
complex relative errors. Use the same environment for generation and verification.
Binary digests are intentionally build-specific. A machine without RSS reporting
cannot pass the memory gate. Run with `--candidate` on clean version tags to add
the six tag checks. Archive the resulting JSON, source archive and CI logs together.
This audit cannot detect an incorrect physical assumption shared by both methods.

## Numerical acceptance

- [x] Preserve the historical 70-case library. Add ten device studies and ten
  dedicated photonics studies with separate tolerances and convergence records.
- [x] Record every failed grid. For the etalon P09 the iterative solver exhausted
  2,400 iterations with 6 × 6 × 72 subdivisions. Use direct LU for the reference
  comparison. Automatic selection now uses auxiliary GMRES when available
  on these grids. Explicit vertex-patch GMRES still stalls.
- [x] Check high conductivity contrast through 10⁶, eight seeded asymmetric
  inclusion pairs, curved area conservation, cubic convergence and an avoided crossing.
- [ ] Reproduce the full suite from release wheels with three repeats on a second machine.
- [ ] Obtain 17 more independent measured device datasets to reach 20.
  The [92-study follow-up](STATUS.md) adds B01 (measured cavity) to E01
  and E02 (ring spacing and tube resonance). X11 checks a different solver
  on the same geometry. The suite needs 58 further studies to reach 150.
  E03–E20 are interpolation holdouts. Multiple samples on one device count once.
- [ ] Require traceable geometry, units, boundary conditions, input uncertainty,
  instrument resolution, calibration split, measured outputs and redistribution
  permission. Predeclare tolerances and the held-out observable. Report model
  discrepancy separately from numerical uncertainty.
- [ ] Test imported customer assemblies with material overrides and face loads
  through a dimension edit, remesh, solve and round trip. A lost contact or
  face must be reported before solving.
- [ ] Verify solver diagnostics across physics. Every result needs a termination
  reason, residual or stated alternative, applicable conservation check, observable
  change or explicit unavailability, and a suggested action on failure.

## Capacity on one machine

Run `python validation/scaling_targets.py --large` and
`python validation/vector_capacity.py` from the engine directory.
These are single observations on a 16 GiB Apple Silicon host with other tasks
active. Timing boundaries differ by model. No cross-platform speed claim follows.

| Problem | Elements | Seconds | Accuracy measure |
|---|---:|---:|---|
| Heat | 1,053,696 tetrahedra | 2.21 | Maximum absolute error 1.90 × 10⁻¹⁰ K |
| Electrostatics | 1,053,696 tetrahedra | 2.18 | Maximum absolute error 1.90 × 10⁻¹⁰ V |
| Elastic bar | 511,104 tetrahedra | 6.74 | Relative stress error 6.49 × 10⁻¹⁰ |
| 3D TEM guide | 250,080 tetrahedra | 2.80 | Complex transmission error 3.21 × 10⁻⁵ |
| Square duct | 500,000 triangles | 1.04 | Relative flow error 1.30 × 10⁻⁵ |
| Vector TE10 guide | 100,000 triangles | 7.56 | Absolute index error 7.93 × 10⁻⁷ |

The combined scaling process peaked at 1,917 MiB. The separate TE10 process
peaked at 1,371 MiB. The square duct uses fully developed flow. The slender TEM
guide has favorable sparse fill. An arbitrary 3D cavity or transient CFD problem
can require much more memory at the same element count.

## Interface and stability

- [x] Record 159 public engine names and 379 signatures or descriptors in
  the combined snapshot. Test all 88 top-level functions for keyword-only
  inputs, resolvable return types and consistency between function and export names.
- [x] Preserve the fixed sidebar and existing navigation. Verify mobile units,
  viewport bounds, figure composition, camera capture and independent slice positions.
- [x] Preserve the complete original collection before overwriting malformed
  2D recovery records. Abort the write if the backup cannot be stored.
- [x] Use one ofem/2 contract. Reject earlier schemas, inconsistent model
  dimensions and incomplete batch resumes. Open real 2D and 3D batch files
  in the browser reader. No conversion or compatibility layer is shipped.
- [x] Verify cancellation during a live calculation, subsequent reuse and
  reclamation. A separate 96-solve heat run observed zero workers after jobs
  32, 64 and 96. Server RSS rose from 66.64 to 67.33 MiB.
- [x] Run CTest under UndefinedBehaviorSanitizer. Inspect disjoint worker
  ranges, future lifetimes, NumPy ownership and process cleanup.
- [ ] Run AddressSanitizer and ThreadSanitizer on Linux. On this Mac both
  runtimes failed before meaningful testing, including with an empty C++
  executable. AddressSanitizer blocked during initialization. ThreadSanitizer
  exited on SIGSEGV. The engine workflow now runs all three separately.
- [ ] Confirm unit, shape, warning and exception contracts for each stable API.
  Classify unfinished functions as experimental before committing to 1.x stability.
- [ ] Test full disk recovery, simultaneous edits in separate tabs and interrupted saves.
- [ ] Run a 24-hour cancellation, repeated remesh and reopen test. Track RSS,
  worker count and GPU context count. Investigate monotone resource growth.
- [x] Solve all 97 gallery defaults (56 planar and 41 volume entries) with
  `make catalog`. The output in `build/catalog.json` records field checks and
  timings. This is a smoke test. Use the reference suite for physical accuracy.
- [ ] Resolve all reproducible crashes, silently stale results and data loss.
  Repeat with sanitizers and compare saved project semantics after reload.

## Release sequence and evidence ownership

| Stage | Required output |
|---|---|
| 0.33 | Matched engine and Studio builds, optical evidence and format notes |
| 0.34 | Signed-off API inventory and compatibility policy |
| 0.35 | Failure handling and resource stress report |
| 0.36 | Published validation report with measurement uncertainties |
| 0.37 | Workload scaling and memory report on two hosts |
| 0.38 | Recovery, accessibility and project round-trip test matrix |
| 0.39 | Clean install, documentation, examples and wheel matrix |
| RC1 | Feature freeze and independent user trials |
| RC2 | Repeat failed cases, regression fixes and release notes |
| 1.0 | Approved release artifacts, citation metadata and public demo |

These are proposed milestones. Do not infer completion from a version number.
For the beta, ask an optical researcher to reproduce P01 and an engineer to
import an unfamiliar assembly. Have each record setup time, inputs, expected
output, version, failure steps and an anonymized project. Collect consent before
publishing feedback or files. Publication, DOI assignment and journal submission
remain separate actions.
