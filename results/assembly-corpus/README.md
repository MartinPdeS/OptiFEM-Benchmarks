# IC03 · STEP assemblies and mechanical components

## Population and provenance

This study samples 19 external STEP files across three sources. The
[manifest](manifest.json) pins every model by path and SHA-256. No source
geometry, contact definitions or mesh coordinates are redistributed.

* [pythonocc-demos models](https://github.com/tpaviot/pythonocc-demos/tree/0bbdf10e716222370ad300e4bb88994e7d9fb5cb/assets/models)
  contributed six STEP examples. The selection covers the KR600 robot
  (Siemens NX 7.5), an RC suspension (Autodesk Inventor 2018), 11752
  (Autodesk Inventor 2013), a ventilator (CATIA V5) and two AS1 exports
  (Datakit/Open CASCADE and Pro/ENGINEER). We excluded the face-recognition
  and spline cage demonstrations. These are public examples with external
  ownership. Consult the respective source terms before reuse.
* [FreeCAD-library](https://github.com/FreeCAD/FreeCAD-library/tree/398e28462638aa1ce4d234d187b169a271d557bf)
  supplied eleven components or assemblies. The library credits each part's
  authors under CC BY 3.0. In each selected category in the manifest we
  used its first STEP path under 1,000,000 bytes in repository tree order.
  The cylinder header identifies SolidWorks 2010. The remaining files come
  from FreeCAD or its OCC translator.
* The Gmsh 4.15.2 Python distribution supplied both STEP files from its
  Boolean examples. They identify UG/Theorem Solutions (AS1) and ST-Developer
  (component8). See the [Gmsh distribution](https://gmsh.info/) for terms.

The originating systems above are STEP header strings. This study ran only
the exported geometry. It did not run those vendor applications or measure
their meshers. Model complexity and family representation vary. AS1 has
three related exports and is counted per file. The Pro/ENGINEER version
contains inch conversions and produces a radically different total volume.
Do not treat these exports as identical geometry or independent designs.
A filename can be misleading. The block-and-three-pile model, for example,
imports as a single solid.

## Reference and import results

FreeCAD validated 17 of 19 models. The servo rod had no solid volume. The
Inventor suspension exceeded both reader deadlines, so its status remains
unknown. Among the 17 validated files, ten contained one solid and seven
contained multiple solids. **Four of the seven assemblies** and all ten
single-solid files passed the import comparison. The four assemblies were
the Datakit and Theorem AS1 exports (18 solids each), the GT2 pulley
(three solids) and the simple door (four solids).

The NX robot had 61 solids and 4,123 faces in FreeCAD. OptiFEM rejected
an unattached edge on this model and on the 18-solid Pro/ENGINEER AS1
export. It found a positive overlap of approximately 27.82 mm³ on the
four-solid SolidWorks cylinder. These are diagnostics under this import
policy, without independent confirmation of the design intent.

## Protocol

One worker at a time, one thread per numerical library, no healing or input
modification. Each reader has 18 seconds per file including process startup.
Debian FreeCAD 1.0.0 (OCCT 7.8.1) checks shape validity, solid closure and
positive finite volumes. OptiFEM uses `checked_import` via Gmsh 4.15.2 and
also checks for unattached topology and interfering solids. The two readers
share OCC technology. FreeCAD validity alone does not establish an absence
of overlap. No component is removed to force a pass.

Admission requires both readers, the same nonzero solid count, equal face
counts and sorted per-solid volumes within 10⁻⁵ relative. All volumes in
[checks.jsonl](checks.jsonl) use m³. An assembly has more than one solid.
Each eligible file gets a fresh 15-second worker for import, checked meshing
and a DC patch. Timeout includes startup and is inconclusive. Wall times
reflect a shared Cloud host.

The [IC01 worker](../../tools/industrial_cad.py) uses one linear tetrahedral
region per solid, no declared bonds, nominal spacing *h* equal to the full
bounding diagonal divided by 12, curvature count 24 and four trim intervals.
Topology and orientation checks apply. The limit of 500,000 cells applies
after meshing. No exhaustive nonlocal intersection check is requested.
The fit thresholds are 1% region volume, 2% area on each face and *h*/4
sampled surface deviation. A positive minimum shape ratio alone does not
guarantee useful quality. The unit-conductivity DC patch requires an
interior unknown, maximum affine voltage error ≤ 10⁻⁸ V, normalized current
imbalance ≤ 10⁻⁸ and power within 1% of the CAD-volume reference. This
manufactured field tests assembly and linear solve only.

## First pass

| Eligible group | Attempted | DC pass | Fit rejection | Undeclared contact | Timeout |
|---|---:|---:|---:|---:|---:|
| Single solid | 10 | 4 | 2 | 0 | 4 |
| Multiple solids | 4 | 0 | 0 | 1 | 3 |

The bearing, motor, pile block and dishwasher passed. Together they used
36,406 tetrahedra with minimum mean ratio 0.0740. Maximum voltage error
was 8.89 × 10⁻¹⁶ V or less and power error was below 0.773%. The sprocket
and component8 missed the 2% face-area limit at 2.094% and 11.342%.
Three assemblies (two AS1 variants and the GT2 pulley) exceeded the
deadline. The simple door exposed three shared faces between part 0 and
parts 1, 2 and 3. The first-pass model declared no bonds, so rejection
preserved the explicit contact policy.

## Supplemental contact trial

The [separate replay](bonded.jsonl) is limited to the two eligible models
with two to four solids. It hypothesizes a perfect bond across **every**
finite shared face identified by `classify_contacts`. No bond is granted
for a gap, edge or point. This is a hypothetical engineering condition and
does not establish the manufacturer's intent. The replay removes the local
trim field and allows 30 seconds. All fit and patch tolerances stay fixed.
Multiple controls changed, so any outcome difference has no unique cause.

The GT2 pulley reached the longer deadline. The four-solid door passed
with one free interior node. The [finer door replay](refined.jsonl)
reduces *h* fivefold (diagonal divided by 60) under the same assumed
bonds. It passed with 394 interior unknowns. The two meshes reproduced
the three CAD contact areas of 1,518, 1,795.5 and 1,795.5 mm² within
10⁻⁸ relative. The other three CAD pairs had clearances of 4, 7 and 14 mm
and no mesh contact. This is a separate scenario, excluded from the
first-pass total.

| Door metric | Nominal | Finer |
|---|---:|---:|
| Tetrahedra | 1,306 | 19,146 |
| Minimum mean ratio | 0.03862 | 0.000525 |
| Maximum nodal error (V) | 1.11 × 10⁻¹⁶ | 4.44 × 10⁻¹⁶ |
| Relative power error | 3.33 × 10⁻¹⁶ | 1.33 × 10⁻¹⁵ |

The refined mesh contains at least one very poor element despite the
accurate affine field. Production quality, general convergence and
robustness on larger assemblies remain unproven.

## Reproduction

Run from the Benchmarks repository using a clean Python environment with
the CAD extra, Gmsh 4.15.2 and OptiFEM `002cf06`. The external validation
step uses the system FreeCAD Python bindings. The fetch command creates
a new local folder and checks the content hashes before saving each file.
The Gmsh assets are resolved relative to the Python environment.

```bash
set -eu
work=$(mktemp -d)
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m tools.assembly_corpus fetch "$work/step"
PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 -m tools.assembly_corpus reference "$work/step" "$work/ref.jsonl"
python -m tools.assembly_corpus engine "$work/step" "$work/import.jsonl" --prior "$work/ref.jsonl"
python -m tools.assembly_corpus mesh "$work/step" "$work/checks.jsonl" --prior "$work/import.jsonl"
python -m tools.assembly_corpus bonded "$work/step" "$work/bonded.jsonl" --prior "$work/checks.jsonl"
python -m tools.assembly_corpus refine "$work/step" "$work/refined.jsonl" --prior "$work/checks.jsonl"
```
