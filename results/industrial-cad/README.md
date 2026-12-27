# IC01 · external STEP and BREP transfer

## Frozen scope and gates

Select all 37 top-level BREP files and both STEP files from Debian
occt-misc 7.8.1+dfsg1-3. Include the Schenkel STEP example from
freecad-common 1.0.0+dfsg-8+deb13u3 and KiCad's Edgeberry Cartridge
faceplate from kicad-templates 9.0.0-1. These independent package samples
were held out from the earlier electronics IDF study. They include
related models and several deliberate geometry primitives. They are
not certified customer parts or a random sample of manufacturers.

Before evaluation separate the OCCT generic examples Ball, MAT, edge,
face, face1, face2, shell1, solid, terrain and wedge_ok from the other
component and assembly examples. Include every file in the outcomes.
Do not count the internal synthetic CI01–03 models or previously exercised
Gmsh samples in this study.

* Use checked import with no healing, assuming millimetres for unitless
  BREP. Reject open, loose, intersecting or otherwise unsupported geometry
  under the engine's existing rules. No bonds are inferred from contact.
* Keep all parts, assign each its own region, and attempt one conforming
  linear mesh using the bounding diagonal of the full model divided by
  12 as the bulk spacing. Use curvature 24 and four local trim intervals,
  positive orientation, at most 500,000 cells after generation, per-solid
  relative volume error ≤ 1%, per-face area error ≤ 2%, and sampled
  surface deviation ≤ one quarter of bulk spacing.
* On accepted meshes solve a unit-conductivity electrical patch problem.
  Require maximum nodal error ≤ 1e-8 V, power error ≤ 1% relative to the
  CAD volume reference, and absolute net current ≤ 1e-8 times the total
  reference power divided by 1 V. No free nodes means inconclusive.
* Use an isolated worker with 20 seconds per input including startup,
  with up to three concurrent workers. Record resource stops separately
  from validation rejections. Never drop inputs after observing outcomes.

## Primary outcomes

[Per-file record, source hashes and environment](run.json)

| Inputs | Total | Passed import | Import rejected | Undeclared bonds | Fit rejected | Timed out after import | Passed through solve |
|---|---:|---:|---:|---:|---:|---:|---:|
| Component and assembly samples | 31 | 20 | 11 | 3 | 3 | 7 | 7 |
| Generic controls | 10 | 3 | 7 | 0 | 0 | 1 | 2 |

Each row partitions into import rejections, undeclared
bonds, fit rejections, timeouts and passes. The two groups overlap in
geometric content despite distinct file digests. For example, solid.brep
and mal_tige.brep produced the same counts and electrical results.
File-level counts cannot be interpreted as independent shape statistics.

The seven component passes were MODERN_MVCooker_1, its opened variant,
MODERN_Table_1, mal_ecrou, mal_tige, mal_vis and the Edgeberry faceplate.
The largest relative power error was 0.8072% on mal_vis. None of the
tested multipart models passed the default no-bond protocol.

### Failure review

* The importer reported missing solids, open or degenerate edges, and
  an overlap of 2.13e-14 m³ between two parts of the opened sink.
  Axis_of_bearing raised a Gmsh exception with no diagnostic text at
  OCC synchronization. These are importer outcomes. A rejection alone
  cannot establish that the source geometry is invalid.
* Pump_Nut missed the face-area target at 7.96%. Pump_TopCover had a
  2.80% worst area error and an unusually large sampled projection
  distance of 0.200 m against a 0.00986 m limit. Investigate the
  projection and owning surface before assuming this is a physical gap.
  The screw missed the volume gate with 1.037% error.
* All eight timeouts occurred in the meshing and verification stage.
  They are inconclusive under this resource budget. The maximum cell
  count is checked after Gmsh generation and cannot bound peak memory.

### Separate bonded sensitivity experiment

[Contact declarations and outcomes](bonds.json) cover only the three
primary rejections for undeclared bonds. Use a hypothetical perfect bond
between parts 0 and 1 of the opened cooker and refrigerator. On the exhaust
bond 0 to 1 and 1 to 2. Part numbers are zero-based import order for the
specified file bytes and software stack. The runner refuses these assignments
if a digest changes. These choices do not establish the manufacturer's
intended interfaces. They are excluded from primary success counts.

| OCCT assembly | Solids | Cells | Minimum mean ratio | Power error |
|---|---:|---:|---:|---:|
| Opened cooker | 2 | 7,038 | 0.06258 | 0.00295% |
| Exhaust | 3 | 11,977 | 0.000141 | 0.07884% |
| Refrigerator | 2 | 23,334 | 0.00586 | 0.00203% |

All three declared configurations passed. The exhaust has an especially
poor minimum cell shape. This patch cannot certify a mesh for concentrated
fields, interface stresses or boundary layers. No minimum mean-ratio
threshold beyond positive validity was imposed.

Each patch imposes (x − xmin) / (xmax − xmin) volts on every boundary node
with 1 S/m conductivity and zero source. The affine exact solution is
representable by P1 tetrahedra. Analytical power is the sum of CAD volumes
divided by the squared mesh x span in SI units. This primarily checks
connectivity, assembly and geometric volume. The engine's sampled distance
check is not a continuous surface bound. Global nonlocal element intersection
tests are outside this study.

### Separate time-budget sensitivity

Replayed the three single-body timeouts with 60 seconds each and unchanged
numerical gates. The 409-face Schenkel STEP model passed with 105,420
tetrahedra and 0.0323% power error in 36.8 seconds. Its minimum mean ratio
was only 0.00157. The bottle and linkrods missed the area threshold at
3.53% and 2.329%, respectively. [Extended results](extended.json)
are a diagnostic subset and leave the primary outcomes unchanged.

## Sources and reproduction

No CAD files are redistributed. Sources are local Debian package data.
Consult the package-specific licence and attribution notices under
`/usr/share/doc/<package>/copyright` before using or sharing geometry.
The OCCT data are under `/usr/share/opencascade/data/{occ,step}`.
The other inputs are `/usr/share/freecad/examples/examples/Schenkel.stp`
and `/usr/share/kicad/template/Edgeberry_Cartridge/faceplate/Edgeberry_Hardware_Cartridge_faceplate.step`.
Details are in the [OCCT](https://packages.debian.org/trixie/occt-misc),
[FreeCAD](https://packages.debian.org/trixie/freecad-common) and
[KiCad](https://packages.debian.org/trixie/kicad-templates) package listings.
Use the runner accompanying this study. The JSON benchmark commit is the
base from which the runner was developed. The engine revision is 2ee61cf
and the optional Gmsh runtime is 4.15.2.

```sh
python -m pip install -e ".[cad,testing]"
python -m tools.industrial_cad --output build/industrial-cad.json
python -m tools.industrial_cad --bonded-replay --output build/bonds.json
python -m tools.industrial_cad /usr/share/opencascade/data/occ/bottle.brep \
  /usr/share/opencascade/data/step/linkrods.step \
  /usr/share/freecad/examples/examples/Schenkel.stp \
  --timeout 60 --output build/extended.json
python -m pytest -q tests/test_industrial_cad.py
```

For custom **trusted** local files, pass one or more paths instead of
the default corpus. For example, use
`python -m tools.industrial_cad part.step part.brep --jobs 1 --timeout 60`.
The process exit status covers report creation. Inspect each row's
`stage` for the engineering outcome. Worker isolation limits elapsed time
but provides no sandbox for untrusted input. Per-file timing includes
startup and depends on host load.

## Commercial evidence

No matched commercial reference solution, product version and boundary
assignments were available. Searches of the workspace and installed
sample directories for COMSOL and Ansys model files yielded only the
two synthetic MPHTXT parser fixtures. No COMSOL or Ansys solver executable
was found on PATH. The results here measure external geometry handling
and comparison with an analytical patch. A commercial comparison remains
inconclusive.
