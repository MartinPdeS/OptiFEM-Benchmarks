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
