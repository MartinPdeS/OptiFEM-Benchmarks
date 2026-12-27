# Assembly fitting and quadratic scalar diffusion

Run `python -m tools.assembly_order` with the paired engine revision
21166ac or later and its CAD extra installed. Run from this checkout
in a disposable working tree because the command writes
[draws.json](draws.json). Set OMP_NUM_THREADS and OPENBLAS_NUM_THREADS
to 1. The archived runs used Linux, Gmsh 4.15.2 and CPU double precision.
Run `python -m pytest -q tests/test_assembly_order.py` to check the archive.

## Bonded two-material conductor

Export two coaxially aligned square solids in opposite STEP product
orders. Capture the electrodes and parts from the first file. Read the
saved JSON during fitting of the second, require a bond and compare with
one-dimensional conduction. A 1 µm foil at 1 S/m and 200 µm pad at
2 S/m share 1 mm². Apply 1 V to the foil and zero to the opposite pad
face. The analytical resistance is 101 Ω. All other walls are insulated.

| Quantity | First grid | Local retry |
|---|---:|---:|
| Tetrahedra | 347 | 2,109 |
| Minimum mean ratio | 0.01091 | 0.04346 |
| Contact area (mm²) | 1 | 1 |
| Power (mW) | 9.90099 | 9.90099 |
| Maximum nodal error (V) | 4.44e-16 | 1.22e-15 |

The second fit required a minimum mean ratio of 0.015 and used two
passes. The exact solution is piecewise linear. This checks material
order, boundary assignment, bonding and assembly. It cannot predict
accuracy near a singularity. Repairs may exhaust their pass budget on
other thicknesses or at higher thresholds.

## Partial face contact

Bond a 0.4 mm radius cylindrical post to the middle of a 2 mm square
plate. The exact contact area is π(0.4 mm)². With nominal spacing 1 mm,
curvature 16 and a single pass, compare the internal triangular interface
to the exact circle. Keep both volume and per-face acceptance limits at
8% to measure the initial error.

| Local trim intervals | Cells | Relative area error | Minimum mean ratio |
|---|---:|---:|---:|
| None | 652 | 2.5505% | 0.2067 |
| 5 | 1,038 | 2.0184% | 0.2761 |
| 10 | 2,378 | 0.5069% | 0.1393 |

The last grid had the most accurate contact area and the lowest minimum
mean ratio. Both metrics matter when selecting a grid.

## Same geometry with two field orders

Compare a linear and a quadratic approximation on each fixed mesh. Solve
a unit cube with unit thermal conductivity, heat density 2 W/m³, zero
end rises and insulated sides. Hexes transition to prisms through
pyramids and tetrahedra. The exact rise z(1−z) K is quadratic for z
in metres. Both ends extracted 1 W within 1e-10 W on every grid.
Maximum absolute errors use all field nodes, including enriched nodes.

| Intervals | Linear nodes | Quadratic nodes | Linear error (K) | Quadratic error (K) |
|---:|---:|---:|---:|---:|
| 4 | 141 | 857 | 0.00850 | 4.34e-14 |
| 8 | 793 | 5,425 | 0.00218 | 2.72e-14 |
| 12 | 2,341 | 16,777 | 0.000974 | 2.87e-14 |

Next solve the 2D annulus with radii 1 m and 2 m and conductivity
1 S/m. Compare the outer reaction to 2π / ln(2) A/m for a 1 V drop.
Use four times as many polygonal sectors as radial intervals. The
quadratic enrichment keeps the same straight chords.

| Intervals | Linear nodes | Quadratic nodes | Linear error | Quadratic error |
|---:|---:|---:|---:|---:|
| 4 | 80 | 288 | 1.58770% | 0.20282% |
| 8 | 288 | 1,088 | 0.39300% | 0.02511% |
| 12 | 624 | 2,400 | 0.17435% | 0.00743% |

The higher-order field reduces the annular conductance error at each
fixed grid. Even at 288 unknown positions the coarse quadratic result
is more accurate than the finer linear one. These examples do not test
curved isoparametric geometry, vector elements or unstructured hybrid
imports.
