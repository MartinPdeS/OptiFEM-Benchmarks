# CAD integration and recovery

The [IC02 study](../kicad-step/README.md) defines the population, source archive,
licence, reader versions, exact primary engine snapshot and acceptance criteria.
This follow-up keeps the original scores fixed. Each row joins by STEP SHA-256.

## Qualification

The updated importer matched FreeCAD solid and face counts and per-solid
volumes on all 989 eligible inputs. It rejected the ten unorientable toroidal
cases and one overlapping assembly. This is a regression check after inspecting
the failures. Both readers use Open CASCADE. The 1,000 distinct files include
family variants selected for small file size. They do not represent 1,000
independent industrial designs or an unseen test set.

The primary mesh and DC test passed 855/989 (86.45%). The 134 other outcomes
were 76 geometry fit rejections, 50 timeouts, five worker failures, two
meshes without interior unknowns and one mesh rejection. All remain in the
denominator. Exceeding 99% requires 980 passes. Of the 855 passes, 47 had
minimum tetrahedron mean ratio below 0.01. Positive orientation alone gives
no useful lower bound on shape quality. IC02 measures sampled surface distance
and leaves exact nonlocal intersection checks off. It cannot certify absence
of all invalid elements.

## Follow-up trials

The first interrupted experiment (recovery.jsonl) retained the first 28 fit
misses or timeouts in hash order. It increased the curvature resolution for
fit failures and allowed 60 seconds per case. Eighteen passed. The second
experiment (balanced.jsonl) uses a 40 second cap and one alternative grid per
case. It reduces curvature resolution for timeouts, adjusts spacing for volume
misses and missing interior nodes, and tries finer meshes after worker failures.
The original mesh rejection has no applicable retry here. Both experiments
retain the original geometry budgets including the original h/4 deviation
limit and the same DC checks. Thread contention and changed time limits affect
these results. No retry establishes a first-pass success or speedup.

The second experiment passed 71/133, recovering 49 fit misses, 20 timeouts
and both cases without interior unknowns. Four of these 71 passes had minimum
mean ratio below 0.01. The other outcomes were 45 fit rejections, 12 timeouts
and five other rejections. Fifteen successes overlapped the first experiment.
Together the trials added 74 distinct passes. **929/989 (93.93%) passed at
least once** across mixed budgets. Sixty remain unresolved. Reaching the
target would take 51 additional passes even under this exploratory accounting.

## Focused experiments

* **LED_D5.0mm_FlatTop.step** already passed the DC test. With an opt-in
  1 nm collapse tolerance two short trims were removed. Both CAD models
  have 16 faces and relative volume change below 10⁻⁸. The minimum mean
  ratio rose from 0.00000972 to 0.2696. The number of cells below 0.01
  fell from two to zero, with 2,039 and 2,053 cells respectively. Power
  error stayed below 0.79%. Only the repaired run required a 0.01 floor.
  This single case earns no additional pass.
* **Pump_TopCover.brep** from [IC01](../industrial-cad/README.md) passed after
  curvature settings 24, 30 and 38 with analytic projection. Both the analytic
  and subsequent spline trials produced 31,398 cells, minimum ratio 0.0571
  and 0.483% power error. The 65.23 and 42.56 second observations exceed the
  original 20 second cap. CPU contention differed.
* **IC01** includes a separate three-worker replay with 6/31 component
  passes, ten timeouts, ten import rejections, two fit rejections and three
  mesh rejections. Its recorded base b5e98e6 had concurrent projection edits.
  Treat it as exploratory. Controls are separate from components.

## Reproduction

Run from the benchmark root. Use the archived IC02 instructions for the primary
run. For the integration scripts use OptiFEM 0a75946 with Gmsh 4.15.2.
Focused trials were recorded during development. Set `root` to the unpacked
KiCad tree and `pump` to the IC01 pump cover. Start with fresh output paths.
The last command checks the committed records without downloading CAD.

```sh
mkdir -p build
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m tools.cad_audit --root "$root" --output build/preflight.jsonl
python -m tools.cad_recovery "$root" --timeout 60 --jobs 1 --limit 28 --output build/recovery.jsonl
python -m tools.cad_recovery "$root" --balanced --timeout 40 --jobs 1 --limit 32 --output build/balanced.jsonl
python -m tools.cad_recovery "$root" --balanced --timeout 40 --jobs 3 --output build/balanced.jsonl
python -m tools.trim_quality "$root" >build/led.json
python -m tools.fit_followup "$pump"
python -m tools.industrial_cad --jobs 3 --timeout 20 --output build/ic01.json
python -m tools.cad_audit
```
