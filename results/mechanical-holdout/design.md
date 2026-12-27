# IC04 preregistered design

Use the pinned FreeCAD-library tree. For each category, take STEP/STP files
at or below the size cap. Sort by SHA-256 of UTF-8 repository-relative
path. Exclude IC03 paths, duplicate content and previous benchmark digests.
Select up to three files per category. Verify each against its Git blob ID.
Preserve all resulting admissions, failures, deadlines and rejections. Never
replace a file after any reader is run. No per-model tuning or replay.

Independent FreeCAD and checked OptiFEM imports must agree on positive
closed solids, total face count and sorted per-solid volumes within 1e-5
relative. Exclude FreeCAD-invalid shapes and detected solid overlaps.
Grant no bonds. Use the aggregate bounding diagonal divided by 12 as
initial spacing and one quarter of that spacing as the deviation limit.
Apply protocol.json to fit_imported_cad. Require independently recomputed
positive signed tetrahedral volumes, total volume within 1% of FreeCAD and
minimum mean ratio at least 0.01. Require the IC01 affine DC patch with
interior unknowns, maximum nodal and normalized balance errors ≤ 1e-8,
and relative dissipated power error ≤ 1% against the FreeCAD volume.
Count all files and report admission and final passes separately.
