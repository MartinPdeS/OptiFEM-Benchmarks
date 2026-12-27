# Local repair on four STEP components

We selected all four single-body meshes below a minimum mean ratio of
0.01 in the [earlier measured fits](../external-step/README.md). These
are known difficult inputs selected after examining their results. The
threshold is a diagnostic floor and does not qualify elements for a
specific simulation.

## Mesh and solve results

| FreeCAD part | Cells before → after | Below 0.01 before → after | Minimum before → after | Total passes | Quadratic RMS before → after (mV) |
|---|---:|---:|---:|---:|---:|
| SOD_523 | 1,185 → 5,611 | 8 → 0 | 0.005090 → 0.014236 | 2 | 1.3544 → 1.1890 |
| SOT_323_3 | 16,624 → 18,444 | 2 → 0 | 0.000816 → 0.056939 | 3 | 1.9215 → 1.9303 |
| SOT_96 | 62,964 → 88,126 | 131 → 0 | 0.003799 → 0.012040 | 3 | 2.1444 → 2.0547 |
| TSM_103_01_L_DV_A | 26,012 → 37,066 | 4 → 0 | 0.004749 → 0.039568 | 2 | 1.4907 → 1.5158 |

All four minimum and first-percentile mean ratios improved. The combined
cell count grew 39.8%, with a 4.74× increase on the smallest mesh. Every
mesh passed signed-volume, area and sampled geometry checks. All four
final affine voltage errors were under 2e-15 V and all final power errors
were below 0.037%. The RMS error of the quadratic field decreased 12.21%
and 4.18% on SOD_523 and SOT_96. It increased 0.46% and 1.69% on the
other two parts. A shape threshold alone cannot control solution error.

## Procedure

Use the original sources identified by SHA-256. Start both runs at
the last curvature count and original spacing of the earlier fit.
The first run uses one pass and no quality floor. The second requires
0.01 and permits at most four passes, including the first mesh.
The engine selects at most 16 low-quality cells per retry and accumulates
local size fields centred at their centroids. Regeneration can change
connectivity throughout the domain. Every candidate must meet the 1%
volume and 2% per-face area limits, maximum sampled deviation of one
quarter of base spacing, and 500,000 cell cap. A missed threshold is
reported as failure. The archive retains all four rows.

The benchmark calculates signed determinants and all six edge lengths
directly from coordinates and connectivity. For positive volume V,
mean ratio is 12(3V)^(2/3) divided by the sum of squared edge lengths.
Only the final and initial draws are evaluated independently.

Solve two unit-conductivity problems on each polyhedral mesh. Let t be
the normalized x coordinate from 0 to 1, with x span L in metres.
Prescribe boundary values of each reference field on every boundary node.

* For voltage t, compare nodal values and total reaction power to the
  affine solution and CAD volume divided by L².
* For voltage t(1−t), prescribe a source of 2/L². Integrate the square
  of the difference from the exact field over all tetrahedra using
  degree-four barycentric moments. Divide by the meshed volume and
  take the square root. This includes interpolation error between nodes.
  The separate nodal RMS in the archive interpolates just the nodal
  differences, so the two quantities can move in opposite directions.

These tests assess the numerical method on each actual meshed domain.
They do not bound solution error on a different physical boundary or
certify arbitrary projects. Local remeshing does not guarantee improvement
on a new component.

## Reproduction

Use engine 140ac3a or later with the CAD extra, Gmsh 4.15.2 and the
FreeCAD IDF directory from Debian freecad-common 1.0.0+dfsg-8+deb13u3.
Run from the benchmark checkout.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m tools.quality_repair /usr/share/freecad/Mod/Idf/Idflibs > replay.jsonl
python -m pytest -q tests/test_quality_repair.py
~~~

[Raw paired results](draws.jsonl) include error magnitudes, grid counts,
quality percentiles and failed cell counts at each repair step.
