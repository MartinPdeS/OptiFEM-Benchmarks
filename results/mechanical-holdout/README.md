# IC04 · Mechanical STEP holdout

**15 of 21 admitted files passed all checks** (71.4% of admitted files,
62.5% of the original 24). The [per-file records](results.jsonl) include
reader measurements, fit diagnostics and patch results. Timeouts count
against completion. These results apply to the frozen protocol only.

| Directory | Inputs | Not admitted | Mesh rejected | Timed out | Passed |
|---|---:|---:|---:|---:|---:|
| Fasteners | 3 | 0 | 0 | 0 | 3 |
| Bearings | 3 | 0 | 0 | 2 | 1 |
| Profiles EN | 3 | 0 | 0 | 0 | 3 |
| Mountings | 3 | 0 | 1 | 0 | 2 |
| Pulleys | 3 | 0 | 1 | 2 | 0 |
| Motors | 3 | 0 | 0 | 0 | 3 |
| Cylinders | 3 | 3 | 0 | 0 | 0 |
| Fixings | 3 | 0 | 0 | 0 | 3 |
| **Total** | **24** | **3** | **2** | **4** | **15** |

All 15 passes were single solids accepted on the initial grid. The run
does not establish any benefit from retries. Neither admitted assembly
passed. SC8UU produced two undeclared shared interfaces and GT2Pulley
changed a part volume during fragmentation. The 6803-2RS and 624ZZ
bearings, GT2Pulley-V3 and GT2 smooth-bore pulley reached the deadline.

The 15 accepted meshes used 111,628 tetrahedra in aggregate. The smallest
independently computed mean ratio was 0.020455. Independent minima differed
from the engine values by at most 1.67 × 10⁻¹⁶. The largest relative
FreeCAD volume error was 0.84135%, and the worst relative face-area error
was 1.37264%. The DC solves had 4 to 781 free unknowns. Maximum nodal
error was 1.12 × 10⁻¹⁵ V or less, normalized imbalance was below 3.90 × 10⁻¹⁴
and the worst FreeCAD-based relative power error was 0.84135%.

## Design and scope

The study froze the [design](design.md) and [limits](protocol.json) in
`46e1fcf` before selecting geometry. Commit `ec7505d` pinned the
[24 inputs](manifest.json) before either import. The
[runner](../../tools/mechanical_holdout.py) was committed in `e4bc13b`
before fitting. No failed file was replaced and no mesh was replayed.

Source geometry belongs to the individual contributors to the
[FreeCAD parts library](https://github.com/FreeCAD/FreeCAD-library/tree/398e28462638aa1ce4d234d187b169a271d557bf).
The [library terms](https://github.com/FreeCAD/FreeCAD-library/blob/398e28462638aa1ce4d234d187b169a271d557bf/README.md)
specify CC BY 3.0 and attribution to each model's authors. Only path
identifiers, hashes and measurements are included here. The manifest
records the upstream Git blob ID and file SHA-256 for each path.

Each of eight preselected directories contributes the first three eligible
files ordered by the SHA-256 of their UTF-8 repository paths. The selector
excludes the previous IC03 paths, duplicate bytes and digests in earlier
benchmark archives through `166a8de`. The inputs range from 6,215 to
349,034 bytes. This is a **file-level holdout**. Related hardware families
were seen in IC03, including other pulley and cylinder variants. The sample
is small and stratified, with equal weighting per directory and a file-size
cap. It cannot represent the wider population of mechanical assemblies.

## Admission

FreeCAD 1.0.0 (OCCT 7.8.1) checks shape validity, closure, positive solid
volumes and pairwise common volume. OptiFEM `da7086c` runs `checked_import`
through Gmsh 4.15.2. Each reader has 12 seconds per file, including startup.
Require matching solid count, face count and sorted per-solid volumes within
10⁻⁵ relative. Both readers use Open CASCADE, so the pipelines share kernel
limitations. Aggregate checks do not prove topological equivalence.

All 24 had valid closed solids. Three four-solid pneumatic cylinders had
positive overlaps. FreeCAD independently measured maximum pair intersections
of 10.688, 10.688 and 27.819 mm³. OptiFEM rejected all three for overlap.
The 21 admitted files contain 24 solids. Their sorted volumes matched
exactly in the recorded floating-point data. No material bonds were assigned.

## Fit and independent checks

Each admitted file gets **one 25-second wall budget** for fresh import,
up to three profile passes, mesh audit and DC solve combined. Two jobs
ran concurrently with one thread per numerical library on a shared Cloud
host. A timeout is inconclusive and retained in the denominator. The worker
records terminal results only, so the last stage reached inside a timed-out
fit is unknown.

Initial spacing is the aggregate bounding diagonal divided by 12.
The profile strategy starts with curvature 24 and four trim intervals.
Generation recovery and quality repair are enabled. Each accepted mesh
must have at most 500,000 linear tetrahedra, 1% region volume error or
less, 2% error or less per face, sampled deviation at most one quarter of
initial spacing and minimum mean ratio at least 0.01. The cell limit applies
after generation. Neither exhaustive intersection testing nor strict
whole-face distance certification was requested.

The independent audit uses signed scalar triple products on the output
tetrahedra. Each signed volume *V* must be positive. The recomputed total
must match the FreeCAD volume to 1%. The independent mean ratio is
12(3*V*)^(2/3) divided by the sum of all six squared edge lengths.
Apply the same 0.01 floor to this value.

The [DC patch](../../tools/industrial_cad.py) prescribes voltage linear in
x over the full boundary with unit conductivity and requires free interior
unknowns. The maximum nodal error and normalized current imbalance limits
are 10⁻⁸ V and 10⁻⁸ respectively. Dissipated power must be within 1% of
both volume references divided by the squared x span. An affine patch is
a consistency check, with no inference about convergence on physical loads.

## Reproduction

Run from the Benchmarks root with Git history through `166a8de`, the frozen
engine, the CAD extra and system FreeCAD Python bindings. The original
run used the cached upstream recursive tree JSON with the pinned tree
ID. The selector also accepts `--tree path.json` for offline use when the
corresponding STEP files are already cached. The output files must be new.

```bash
set -eu
work=$(mktemp -d)
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m tools.mechanical_sources "$work/step" "$work/manifest.json"
cmp "$work/manifest.json" results/mechanical-holdout/manifest.json
PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 -m tools.mechanical_holdout reference "$work/step" "$work/reference.jsonl"
python -m tools.mechanical_holdout engine "$work/step" "$work/imports.jsonl" --prior "$work/reference.jsonl"
python -m tools.mechanical_holdout fit "$work/step" "$work/results.jsonl" --prior "$work/imports.jsonl"
```
