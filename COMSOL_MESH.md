# Compare a COMSOL mesh export with an OptiFEM mesh

**Evidence status · Inconclusive.** No external reference mesh was available
for the initial study. The small hand-written fixtures in the parser tests
only exercise file handling and the numerical pipeline. Compatibility with
a specific COMSOL release still needs verification on a genuine export.

## Unit simplex protocol v1

The controlled variable is the mesh. OptiFEM solves the same homogeneous
screened diffusion equation on both grids. A measured pair cannot establish
the accuracy or speed of COMSOL's solver, its generation time or general
meshing parity.

1. Install the OptiFEM engine checkout containing `OptiFEM.mesh_checks`.
   Use the same build throughout a study. In this repository install
   `python -m pip install -e ".[testing]"`.
2. Build the unit square [0,1]² or unit cube [0,1]³ in metres in COMSOL.
   Generate a linear triangle or tetrahedral mesh. Export a single mesh
   object as COMSOL text (`.mphtxt`). Keep the original file, product version,
   mesh settings, model and licence restrictions with the study record.
3. Choose the OptiFEM subdivision count before inspecting errors. Compare at
   similar node counts for approximately equal scalar degrees of freedom.
   Repeat for at least three refinement levels. Use a fresh export at each
   level. The runner reports the two counts explicitly.
4. From the repository root, set `COMSOL_VERSION` to the version that
   generated the file and adapt the paths and counts below.

```sh
mkdir -p build
python -m optifem_benchmarks.comsol_mesh --dimension 2 --subdivisions 32 \
  --reference /path/to/square.mphtxt --comsol-version "$COMSOL_VERSION" \
  --metres-per-unit 1 > build/square.json

python -m optifem_benchmarks.comsol_mesh --dimension 3 --subdivisions 8 \
  --reference /path/to/cube.mphtxt --comsol-version "$COMSOL_VERSION" \
  --metres-per-unit 1 > build/cube.json

python -m pytest -q tests/test_comsol_mesh.py
```

For coordinates in millimetres, specify `--metres-per-unit 0.001`. The chosen
scale must produce the unit domain without translation or snapping. The
runner preserves the declared COMSOL version and a SHA-256 digest of the
reference bytes. It cannot verify the file's origin. A missing file or
omitted reference produces JSON status `inconclusive` and exit code 2.
Malformed data or failed validation stop the run with an error on stderr.

## Supported inputs and checks

The reader accepts MPHTXT header `0 1`, one object of class `Mesh`, version
4, one record per line and linear `vtx`, `edg`, `tri` and `tet` blocks.
It reads the lowest vertex number, validates connectivity and accepts
either zero or one entity index per element. Domain IDs are reported.
Lower-dimensional elements are read for format and index checks. The solver
reconstructs the boundary from the domain cells and applies insulation
everywhere. All domain IDs have identical coefficients in this manufactured
test. This protocol does not validate material or boundary-condition transfer.

Both meshes must have positive signed measures, conforming contacts,
no overlaps or duplicate nodes or cells, total measure within 1e-10 of
unity and exterior facets exactly on the box walls. Use modest grids first.
The global intersection check and sparse direct solve can be expensive.

## Interpreting the JSON

* `status: measured` records two completed solves. No superiority or
  equivalence threshold is implied. The signed differences subtract the
  exported mesh's metrics from the generated mesh's metrics.
* `quality` contains mean-ratio minimum, first percentile, fifth percentile
  and median. `measure_error` is absolute area or volume error in m² or m³.
  `boundary_measure_error` is absolute perimeter or surface area error
  against 4 m or 6 m².
* The [M01/M02 equation](results/meshing-v1/README.md) has exact field
  cos(πx) K on these unit domains. The P1 source interpolates
  (1 + π²) cos(πx) K/s at the nodes. Compare `relative_l2` across grids.
  It integrates squared field error in physical space with six Gauss points
  per coordinate under a collapsed simplex mapping, then divides the norm
  by the exact norm √(1/2) in the corresponding SI units. Quadrature is
  approximate. The additional `rms_K` and `relative_rms` metrics weight each
  node equally and can be influenced by local mesh clustering.
