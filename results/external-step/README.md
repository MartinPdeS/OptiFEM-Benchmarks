# External STEP study · FreeCAD IDF components

## Scope and outcomes

Tested every STEP file in the IDF library of Debian freecad-common
1.0.0+dfsg-8+deb13u3 using Gmsh 4.15.2 on Linux. No source geometry
was edited or redistributed. File names and SHA-256 digests identify
the inputs. This is a fixed collection of electronics parts, with related
models and shared CAD origins. It is not representative of all CAD.

| Stage | Passed | What happened to the remaining inputs |
|---|---:|---|
| Original import | 21/28 | Four spherical pole rejections and three files requiring review |
| Revised import | 25/28 | Two without solids and one with an unattached sheet |
| Initial single-solid mesh | 9/23 | Fourteen missed face-area tolerance |
| Measured retries | 22/23 | One capacitor exceeded the 90 s wall limit |
| Local trim follow-up | 3/3 | Capacitor and two connectors selected after the initial failures |
| Disconnected assembly checks | 2/2 | No shared nodes, no declared bonds |
| Electrical tests across all accepted files | 25/25 | Includes the capacitor follow-up |

The 0805, 1206, 1812 and 2512 SMD files contain rounded residual arcs
at analytic poles. The revised check requires one adjacent sphere or
cone, identical endpoint tags, unknown curve type, incidence one and
length at most 256 machine epsilons times the solid diagonal. SOD_323
and SOT23 still yielded no solid. SOT404 still had a loose sheet.
These are importer outcomes. There is no independent drawing establishing
the validity or dimensions of the source shapes.

## Protocol

Checked linear tetrahedra against 1% relative CAD volume error, 2%
maximum per-face area error, sampled deviation ≤ h/4, positive cells
and 500,000 cells maximum. h is the OCC bounding box diagonal divided
by 12. Initial curvature count was 16. The measured strategy uses the
largest normalized miss to raise the count through up to three passes.
Each pass rechecks the full criteria. Preflight ran with a 60 s deadline,
the single draw with 20 s and fitting with 90 s per input including
process startup. Timing
depends on system load. The cell limit is applied after generation.

The three initial area misses above 10% motivated a separate trial at
curvature 22 with five local trim intervals. This changes two settings
at once. CAP_50SGV_8_10 went from 15.64% worst face error to 0.39%
in 11,800 cells. TSM_103 and TSM_104 each reached 1.14% on the first
local pass, compared with three passes to 1.21% without local fields.

For every accepted body impose V = (x − xmin) / (xmax − xmin) volts
at every boundary node, conductivity 1 S/m and no source. Compare the
computed interior voltage and boundary reaction power against the exact
linear field and CAD volume divided by squared x span. For assemblies
add a separate constant offset of 2i volts to component i. Check positive
CAD clearances and reject shared nodes. The two-part assembly has a
100 µm gap. The three-part model includes two 10 µm gaps. Surrounding
space is omitted. No electric coupling across the gap is modeled.

Across the 22 measured fits, three trim replays and two assemblies,
maximum nodal voltage error was 4.0e-15 V, maximum relative power
error 0.389% and maximum normalized current imbalance 3.0e-14.
The power comparison largely reflects volume accuracy because linear
tetrahedra reproduce the imposed affine solution. These tests check
connectivity, assembly and power balance. They cannot establish accuracy
on concentrated fields, losses or stresses.

## Shape sensitivity

No positive shape threshold beyond validity was imposed during the
initial study. For the three additional single bodies with a fitted
minimum mean ratio below 0.01 outside the trim study, replayed curvature
22 with five trim intervals. Two also received a separate fourfold
reduction in global h without trim fields. Higher mean ratio is better.

| Part | First fitted minimum | With trim | With h/4 |
|---|---:|---:|---:|
| SOT_323_3 | 0.000816 | 0.045501 | — |
| SOD_523 | 0.005090 | 0.005090 | 0.012172 |
| SOT_96 | 0.003799 | 0.002770 | 0.013590 |

For SOT_323_3 the trim change increased cells from 16,624 to 28,669.
For SOD_523 the fine grid needed 43,060 cells instead of 1,185.
A low mean ratio remains a risk even when the electrical patch passes.
Select an explicit minimum ratio based on the physics and study
convergence. The follow-ups are targeted diagnostics and cannot serve
as a blind success rate.

## Reproduction

Run from the benchmark checkout with the paired engine and CAD extra.
Use engine 076fe07 for the original preflight, de68318 for the rounded
pole check and 571a447 or later for the complete workflow. Use separate
empty directories for the three diagnostic subsets. Each command writes
JSON lines. Retain the output paths shown for the solver replays.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
parts=/usr/share/freecad/Mod/Idf/Idflibs
python -m tools.external_step "$parts" --preflight
python -m tools.external_step "$parts"
python -m tools.external_step "$parts" --fit > fit.jsonl
python -m tools.step_conduction "$parts" fit.jsonl
python -m tools.step_assemblies "$parts"
mkdir trim quality fine
cp "$parts"/{CAP_50SGV_8_10,TSM_103_01_L_DV_A,TSM_104_01_L_DV_A}.stp trim/
cp "$parts"/{SOT_323_3,SOD_523,SOT_96}.stp quality/
cp "$parts"/{SOD_523,SOT_96}.stp fine/
python -m tools.external_step trim --fit --trim > trim.jsonl
python -m tools.external_step quality --fit --trim > quality.jsonl
python -m tools.external_step fine --fit --fine > fine.jsonl
for folder in trim quality fine; do
    python -m tools.step_conduction "$folder" "$folder.jsonl"
done
python -m pytest -q tests/test_external_step.py
~~~

Source paths above use Bash brace expansion. The archive keeps unsuccessful
draws. A worker timeout or an exception must be reviewed separately.
