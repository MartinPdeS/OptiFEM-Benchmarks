# CI01–CI03 · CAD exchange and conduction

## Protocol

Build each solid with OpenCASCADE in millimetres. Export to STEP and native
BREP, close the CAD session, then reopen each file in fresh OptiFEM CAD
sessions. Use three linear tetrahedral levels per case and format. The
bulk targets are 0.45, 0.30 and 0.20 mm and curvature targets are 14, 24
and 36 segments per circle. Every part is 1 mm tall.

| ID | Shape in mm | Exact cross section in mm² | Solids | Boundary Euler characteristic |
|---|---|---|---:|---:|
| CI01 | 4 × 3 plate with central through bore of radius 0.55 | 12 − π(0.55)² | 1 | 0 |
| CI02 | Sleeve with outer radius 1 and wall thickness 0.10 | π(1 − 0.9²) | 1 | 0 |
| CI03 | Disconnected 1 × 1 and 1.5 × 1 pads with 0.15 clearance | 2.5 | 2 | 4 |

For cross-sectional area A, perimeter L and height H, compare volume
against AH and surface area against 2A + LH. Solve steady conduction
with conductivity 1 S/m, insulated side walls, and 0 V and 1 V on the
lower and upper faces. The exact field is z/H volts and power is A/H
watts when A and H are expressed in SI units.

## Predeclared gates

* For every round trip require the expected solid count, unchanged CAD
  face count and relative CAD volume and surface errors ≤ 1e-8.
* At every mesh level require positive signed volumes, closed boundary
  edges, matched facet incidence, the expected connected component count
  and boundary Euler characteristic, and current imbalance ≤ 1e-9 A.
* On the finest grid require relative mesh volume and surface errors ≤ 2%,
  relative power error ≤ 2% and nodal RMS potential error ≤ 0.01 V.
  Coarser levels are diagnostic.

## Measurements

All 30 gates passed across six case–format pairs. All 18 meshes preserved
the expected topology. The maximum CAD volume or surface error was
5.97e-14 relative and the maximum current imbalance was 2.62e-18 A.
The [full archive](run.json) includes centroids, facet counts and timings.
Power errors below 1e-12 relative are shown as zero.

| Case | Format | Target mm | Cells | Volume error | Area error | Power mW | Power error | RMS mV |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| CI01 | STEP | 0.45 | 1,188 | 0.2143% | 0.1083% | 11.073342 | 0.2143% | 0.157 |
| CI01 | STEP | 0.30 | 3,222 | 0.0723% | 0.0364% | 11.057658 | 0.0723% | 0.032 |
| CI01 | STEP | 0.20 | 9,088 | 0.0325% | 0.0161% | 11.053265 | 0.0325% | 0.00691 |
| CI01 | BREP | 0.45 | 1,156 | 0.2172% | 0.1074% | 11.073662 | 0.2171% | 0.146 |
| CI01 | BREP | 0.30 | 3,231 | 0.0728% | 0.0364% | 11.057713 | 0.0728% | 0.0333 |
| CI01 | BREP | 0.20 | 9,009 | 0.0324% | 0.0161% | 11.053250 | 0.0324% | 0.0083 |
| CI02 | STEP | 0.45 | 430 | 0.9455% | 0.3276% | 0.591171 | 0.9603% | 1.81 |
| CI02 | STEP | 0.30 | 755 | 1.0861% | 0.2886% | 0.590407 | 1.0882% | 0.543 |
| CI02 | STEP | 0.20 | 1,875 | 0.4896% | 0.1295% | 0.593976 | 0.4903% | 0.421 |
| CI02 | BREP | 0.45 | 431 | 0.5958% | 0.3242% | 0.593307 | 0.6024% | 1.01 |
| CI02 | BREP | 0.30 | 736 | 0.8608% | 0.2952% | 0.591756 | 0.8623% | 0.418 |
| CI02 | BREP | 0.20 | 1,877 | 0.4874% | 0.1292% | 0.593990 | 0.4879% | 0.216 |
| CI03 | STEP | 0.45 | 526 | 0.0000% | 0.0000% | 2.500000 | 0.0000% | 1.1e-13 |
| CI03 | STEP | 0.30 | 756 | 0.0000% | 0.0000% | 2.500000 | 0.0000% | 1.58e-13 |
| CI03 | STEP | 0.20 | 1,799 | 0.0000% | 0.0000% | 2.500000 | 0.0000% | 2.09e-13 |
| CI03 | BREP | 0.45 | 513 | 0.0000% | 0.0000% | 2.500000 | 0.0000% | 1.42e-13 |
| CI03 | BREP | 0.30 | 756 | 0.0000% | 0.0000% | 2.500000 | 0.0000% | 1.85e-13 |
| CI03 | BREP | 0.20 | 1,795 | 0.0000% | 0.0000% | 2.500000 | 0.0000% | 1.97e-13 |

### Interpreting the sleeve result

The STEP power error increased from 0.960% to 1.088% before dropping to
0.490%. A similar effect occurred with BREP. On the sleeve, integrate the
radial field (x/2, y/2, 0) separately over each faceted wall. Its divergence
is one and its end-cap flux vanishes, so the two unsigned fluxes estimate
the volumes enclosed by the outer and inner walls. Their difference agrees
with the tetrahedral volume to 1e-9 mm³.

On STEP the outer volume deficit fell from 0.04382 to 0.02690 mm³ between
the first two levels, while the inner deficit fell from 0.03818 to
0.02042 mm³. Their difference increased from 0.00564 to 0.00648 mm³.
The wall volume therefore got less accurate even as both cylindrical
surfaces improved. For a thin wall, track the net material volume and
the electrical quantity directly.

## Reproduction and limits

Use the engine revision from the archive and the runner committed with
these results. The recorded benchmark hash is the base checkout used
while developing the runner. Install the existing optional CAD extra
and the system libraries needed for Gmsh. The run used Gmsh 4.15.2.

```sh
python -m pip install -e ".[cad,testing]"
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.cad_import --output build/cad-import.json
python -m pytest -q tests/test_cad_import.py
```

STEP uses the OptiFEM CAD export and import methods. BREP uses the
underlying Gmsh writer and OpenCASCADE shape importer in millimetres.
The runner creates temporary files and removes them after the study.
Both paths use OptiFEM CAD meshing and CurrentSolver. Geometry checks
use independent analytical references, sorted face counts, triangular
surface areas, signed tetrahedral determinants, vertex connectivity and
boundary V − E + F. The tests also compare original and imported
solid centroids to 1e-8 mm absolute tolerance.

These are generated parts exchanged within one CAD kernel. They do not
establish compatibility with files from other CAD vendors, healing of
damaged geometry, or transfer of product names and material bindings.
Topology checks do not exclude every remote self-intersection. Timing
samples are single observations and do not establish throughput.

## CI04 · Checked import and automatic fitting

Repeat all six exchanges with the checked engine. Start with a 0.45 mm
bulk size and 12 curvature segments. Allow four passes and 100,000
tetrahedra. Require each part volume and each face area within 1% of
the corresponding CAD measure, maximum sampled surface deviation 5 µm,
and the same connected components and shell invariants as CI01–03.
Require the DC power within 1% of the analytical value and net reaction
below 1e-9 A. Declare no bonded contacts. The two pads must stay separate.

| Case | Format | Passes | Final tetrahedra | Maximum sampled deviation, first → last (µm) | DC power error |
|---|---|---:|---:|---:|---:|
| Bored plate | STEP | 3 | 3,640 | 25.807 → 1.510 | 0.0183% |
| Bored plate | BREP | 3 | 3,636 | 25.725 → 1.515 | 0.0184% |
| Sleeve | STEP | 3 | 3,070 | 32.946 → 2.916 | 0.2499% |
| Sleeve | BREP | 3 | 3,083 | 25.700 → 2.914 | 0.2525% |
| Disconnected pads | STEP | 1 | 526 | <0.001 | <0.001% |
| Disconnected pads | BREP | 1 | 513 | <0.001 | <0.001% |

All six [records](verified.json) passed. The STEP sleeve first met the
volume requirement at 0.2494% error but missed the deviation requirement.
At 24 curvature segments its volume error increased to 1.0861%. At 48
it returned to 0.2498%. Midpoint and centroid sampling tests the local
fit to each supporting surface. It gives no global bound on offset or
wall thickness. Finer curvature resolution does not guarantee a smaller
error in every physical observable.

Reproduce with engine revision b7feeec and the same CAD environment.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.cad_verified --folder build/verified
python -m pytest -q tests/test_cad_verified.py
```

The runner writes generated examples and results into the selected folder.
The test checks the committed archive. Use a fresh output folder.

## CI05 · Assembly contact stress matrix

Vary the orientation of two blocks by 0°, 17°, 45°, 83° and 137°
about the z axis. Use 0.1, 1 and 10 mm blocks, each translated away
from the origin. Run each combination through STEP exchange with eight
contact configurations. Full and half face bonds and separated blocks
must pass. Require the exact bonded area and volume to 1e-7 relative.
Unexpected, missing, edge-only and corner-only bonds and a 10% overlap
must fail with the expected diagnostic. Record every outcome, including
unexpected errors. This matrix tests rigid transforms and topology.

All 120 [decisions](contacts.json) matched the protocol. The 45 valid
cases preserved the required face areas and total volumes. The remaining
75 cases were rejected for their intended reasons. Each group consists
of 15 transforms of the same block arrangement. This is a regression
matrix for contact decisions, not a population sample of vendor files.

To reproduce, run `python -m tools.cad_contacts` from the benchmark root
with engine b7feeec. This writes build/contacts.json. Run
`python -m pytest -q tests/test_cad_verified.py` to check the archive.
