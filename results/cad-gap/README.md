# CG01 · a 100 nm clearance between curved solids

## Protocol and gates

Use OpenCASCADE through OptiFEM's optional Gmsh adapter. Place two spheres
of radius 350 nm inside a cube [0,2 µm]³. Their centres are (0.6,1,1) and
(1.4,1,1) µm. Fragment the volumes and mesh all three regions together.
Keep the bulk spacing at 240 nm and curvature setting at 12 segments per
circle, with linear tetrahedra and one Gmsh worker. Compare no gap sizing
with automatic gap targets of one, two and three intervals. Each level is
a fresh CAD build.

Declare the following thresholds before evaluating the meshes.

* Every level must have all three labels, positive signed volumes, relative
  total volume error ≤ 1e-10 and matching tetrahedral facets. All unpaired
  facets must lie on the exterior cube walls and touch the host. Both
  spherical interfaces must be closed, shared only with the host and have
  vertices on the expected sphere within 0.01 nm.
* Automatic sizing must identify the 100 nm clearance within 0.01 nm.
  At each level require host coverage of the clearance along the line of
  centres with no uncovered intervals longer than 0.001 nm.
* On the finest grid require each sphere's relative volume error ≤ 1%,
  axial gap error ≤ 3 nm and maximum axial host-cell chord ≤ 50 nm.
  Record independent quality percentiles without a shape cutoff.

## Reproduction

Use an editable engine built from the revision recorded in [run.json](run.json).
Install the existing CAD and testing extras in the benchmark environment.
The recorded run used Gmsh 4.15.2 with its system OpenGL dependencies.
The benchmark revision in the JSON is the base checkout where the new
runner was developed. Run the code committed alongside this archive.

```sh
python -m pip install -e ".[cad,testing]"
CXX=g++ python -m tools.cad_gap --output build/cad-gap.json
python -m pytest -q tests/test_cad_gap.py
```

Each level runs in a separate process. Generation time includes CAD
initialization, solid construction, automatic sizing if enabled, Boolean
fragmentation, meshing, native import and session cleanup. RSS covers the
whole process including the independent checks. Each timing is one
observation on a shared host.

## Independent measurements

Reconstruct sorted triangular faces from tetrahedral connectivity. Check
that internal faces have two owners with opposite vertices on opposite
sides of the face plane. Count edge occurrences on each interface to check
closure. Compute signed volumes by determinant and compare each sphere
against 4πr³/3. Mean ratio is 12(3V)^(2/3)/Σℓ² using all six edges.

Intersect the line y = z = 1 µm with each candidate tetrahedron by clipping
the four affine barycentric coordinates to nonnegative values. Ignore point
contacts shorter than 1e-8 nm. The distance between the last exit from the
left sphere and the first entrance into the right sphere is the axial gap.
Merge the intervening host intervals to detect uncovered portions. Report
the largest chord within one host cell and count positive-length intersections.
A line cut can cross small corners, so the count alone can overstate resolution.

The axial gap does not bound separation everywhere. These tests do not search
for intersections between remote cells, check the solution of a PDE or
certify higher-order mappings.

## Results

All eight gates passed. No nonpositive tetrahedra or unmatched interior
facets were detected.

| Target | Cells | Axial gap (nm) | Host cells | Max chord (nm) | Left volume error | Right volume error |
|---|---:|---:|---:|---:|---:|---:|
| Off | 3,610 | 110.010 | 1 | 110.010 | 9.850% | 9.301% |
| 1 | 11,428 | 107.609 | 2 | 99.065 | 2.866% | 2.891% |
| 2 | 37,785 | 101.094 | 4 | 49.494 | 0.741% | 0.737% |
| 3 | 79,961 | 100.890 | 8 | 44.293 | 0.329% | 0.330% |

| Target | Nodes | Min q | p1 | p5 | Median q | Generation s | Audit s | RSS MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Off | 896 | 0.2252 | 0.4688 | 0.5941 | 0.8152 | 0.820 | 0.185 | 62.1 |
| 1 | 2,197 | 0.3905 | 0.4695 | 0.6109 | 0.8363 | 4.231 | 0.355 | 75.3 |
| 2 | 6,493 | 0.3791 | 0.4703 | 0.5970 | 0.8310 | 3.281 | 0.394 | 103.9 |
| 3 | 13,332 | 0.3549 | 0.4687 | 0.5929 | 0.8297 | 9.606 | 0.580 | 151.8 |

Two requested intervals already satisfied the finest-grid geometric
thresholds for this particular model. Three intervals more than doubled
the cell count and reduced the worst sphere volume error from 0.741% to
0.330%. The maximum chord remained above the nominal 33.3 nm size target.
A sizing request is not a guaranteed bound on tetrahedral chord length.

## CG02 · Enforce the measured chord limit

The CG01 maximum chord exceeded the nominal 100/3 nm target. In this
follow-up, start at CG01 level 3 and bisect cells locally along nine
parallel probes. Offset y and z by every combination of −50, 0 and
50 nm from the centre line. Check all nine again on the final mesh
using the independent CG01 clipping routine. Use a 90,000-cell limit.

| Metric | Before | After |
|---|---:|---:|
| Cells | 79,961 | 79,980 |
| Probes above 100/3 nm | 3 | 0 |
| Maximum sampled chord (nm) | 44.293 | 33.166 |
| Minimum mean ratio | 0.35486 | 0.35481 |

The [recorded run](probe.json) added nine tetrahedra for the central
probe and ten for two other lines. All nine measured clearances were
unchanged. Bisection preserves the faceted geometry, including the
original 0.890 nm axial gap error. Minimum shape quality decreased
slightly. No conclusion follows for unsampled lines or field accuracy.

Use the engine at 6e28eea with OptiFEM.probe_refinement and the CG01 prerequisites.
Run `python -m tools.gap_probe` and compare the output to probe.json.
Run `python -m pytest -q tests/test_gap_probe.py` for the archive gates.
