# IC02 · KiCad component STEP qualification

The input population is the KiCad Community component library, version 5.1.7.
Debian distributes the [source archive](https://deb.debian.org/debian/pool/main/k/kicad-packages3d/kicad-packages3d_5.1.7.orig.tar.xz)
and [author and licence notices](https://metadata.ftp-master.debian.org/changelogs/main/k/kicad-packages3d/kicad-packages3d_5.1.7-1_copyright)
(CC BY-SA 4.0 with KiCad exception). Only measurements, identifiers, reader diagnostics
and file hashes are stored here. The CAD files remain external.

## Scope

From 6,183 STEP files, sort by byte length then relative path, keep the first
example of each file SHA-256, and take 1,000. The size bound makes the experiment
practical and selects simpler electronics models (6,550–41,406 bytes) across 26
directories. There are repeated component families and variants. File uniqueness
does not establish geometric uniqueness. For example, among the eligible files
there are 859 distinct sorted solid-volume vectors after rounding to 10⁻¹⁵ m³.
This sample cannot establish success rates for arbitrary STEP files, larger
assemblies, other CAD kernels or a commercial mesher.

## Import audit

The original OptiFEM revision was `b5e98e6`. Each item in `imports.jsonl` contains
the external path, SHA-256 and measurements from two independent reader pipelines.
Both use Open CASCADE, so agreement cannot rule out common kernel errors.
FreeCAD 1.0.0 (OCCT 7.8.1) checks shape validity, solid closure, positive finite
volumes, and pairwise solid common volume. OptiFEM uses its existing Gmsh 4.15.2
checked import with no healing. Require matching solid and face counts and sorted
per-solid volume agreement within 10⁻⁵ relative. All volumes use m³.

| FreeCAD finding | Files | OptiFEM imports accepted | Eligible for checked meshing |
|---|---:|---:|---:|
| Valid and no detected overlap | 989 | 989 | 989 |
| Valid constituent geometry with overlap | 1 | 0 | 0 |
| Invalid shape | 10 | 10 | 0 |
| Total | 1,000 | 999 | 989 |

The 989 eligible files contain 996 solids. Both readers returned identical
floating-point volumes on these models. FreeCAD independently found a
7.854 × 10⁻¹⁰ m³ overlap on `D_DO-35_SOD27_P7.62mm_Horizontal.step`, matching
the OptiFEM rejection. All ten invalid vertical inductors were closed solids but
FreeCAD reported `Unorientable shape`. The original OptiFEM import admitted them.
They earn no credit. The overlap and diagnostic fields were added in a second
FreeCAD pass after confirming unchanged IDs, validity, counts and volumes.

## Mesh and DC patch protocol

Order eligible models by ascending file SHA-256. The initial study
(`meshes.jsonl`) selected the first 128 on the original engine. The larger study
(`analytic.jsonl`) uses a separate frozen working copy with updated projection
and contact checks. Both call IC01's isolated worker, one model per process,
one thread, 15 seconds wall time including startup. Initial and larger studies
used three and four concurrent workers respectively. Other jobs shared the
four CPU allocation, so timeouts are inconclusive and wall times are descriptive.
These runs cannot support a speed comparison.

Use one region per solid, no declared bonds, a single tetrahedral generation pass,
nominal spacing *h* equal to the aggregate bounding box diagonal divided by 12,
curvature 24, trim intervals 4 and 500,000 cells maximum. Enforce the engine's
topology and orientation checks, 1% relative volume tolerance per region, 2%
relative area tolerance per face, and sampled deviation at most *h*/4. Exact
nonlocal intersection testing is disabled. Sampled distance is not a bound on
all surface points. No minimum shape quality threshold beyond positivity is
specified. A mesh passing this experiment may still contain poor tetrahedra.

For each accepted mesh solve DC conduction with unit conductivity and an affine
voltage along x on all boundary nodes. Require interior unknowns, maximum
nodal error ≤ 10⁻⁸ V, normalized current imbalance ≤ 10⁻⁸ and power within 1% of
CAD volume divided by squared x span. This test exercises assembly and a real
solve. Its manufactured field does not model the electrical behavior of the
component. Fit rejections and timeouts are retained in the denominator.

## Full first-pass results

All 989 eligible models were attempted. **855 passed** the geometry checks
and DC patch (86.5% of eligible files and 85.5% of the original 1,000).
These models contain 11,535,226 tetrahedra in aggregate. The worst relative
volume and face-area errors across passes were 0.978% and 1.859%. Maximum
nodal error was 3.24 × 10⁻¹⁴ V or less, normalized imbalance was below
1.46 × 10⁻¹² and maximum power error was 0.978%.

| First-pass outcome | Models | Detail |
|---|---:|---|
| Passed | 855 | Includes an interior DC solve |
| Fit rejected | 76 | First violation was volume in 54, sampled deviation in 14 and face area in 8 |
| Timed out | 50 | Last checkpoint was meshing in 49 and fit rejection in one |
| Worker failure | 5 | Gmsh reported overlapping facets on four Bourns potentiometers and failed to recover the boundary on a 20 mm LED |
| No interior unknowns | 2 | Geometry accepted but no interior solve possible |
| Mesh rejected | 1 | No tetrahedra generated for the 3 mm LED |

**Element quality remains a limitation.** Of the 855 passes, 283 had at least
one tetrahedron with mean ratio below 0.05, 47 below 0.01 and six below 0.001.
The lowest value was 9.72 × 10⁻⁶ in `LED_D5.0mm_FlatTop.step`. The affine field
is representable exactly by linear tetrahedra. This patch cannot certify
conditioning, convergence for other loads, or suitability for production use.

The larger run was interrupted after 862 complete rows. Before resuming, the
stored SHA-256 sequence was checked against the first 862 eligible model hashes.
The remaining 127 were appended in the same order with the same frozen engine,
thread limits and four workers. The SHA-256 of the original 862 JSON lines,
including line breaks, is
`c75071ec26f2f24e7865d2dd7be21ef74863a1481846771b3a08b405a569243e`.
Any later recovery experiments are separate from these first-pass counts.

## Matched comparison and independent trim checks

For the same 128 files, the initial run yielded 96 DC passes, 13 fit
rejections and 19 timeouts. The revised run yielded 102 passes, 11 fit
rejections and 15 timeouts. There are 23 pairs with a timeout on at least
one side. Of the 105 completed pairs, 94 passed both times, nine failed
fit both times and two changed from fit rejection to pass. Timing-dependent
changes cannot be attributed to the projection update.

The two changed fit decisions warrant checking whether the analytic query to
the supporting surface misses the boundary of the actual trimmed face. For each
of these models, regenerate the mesh, verify its cell count and sampled deviation,
then independently reconstruct all boundary triangle centroids and unique edge
midpoints per face. Match every Gmsh face bijectively to a FreeCAD face by
area and center of mass. Query each point against **that trimmed face** with
`Part.Vertex.distToShape`. The match fails on ambiguous assignments or leftover
faces. Only aggregate values are retained in `trimmed.json`.

| Component | Faces | Samples | Original maximum (µm) | Revised support (µm) | FreeCAD trimmed (µm) | Limit (µm) |
|---|---:|---:|---:|---:|---:|---:|
| WLP-4 | 12 | 5,625 | 282.47 | 2.55651 | 2.55651 | 26.5816 |
| BGA-16 | 20 | 15,206 | 314.20 | 4.04838 | 4.04838 | 58.2034 |

Both trimmed maxima satisfy the original thresholds. This is a targeted
check of the changed decisions, with no inference about unsampled points
or other components.

## Engine snapshot

The larger study used an intermediate development snapshot, before the
periodic trim guard was added. For an exact replay, start with a disposable
OptiFEM checkout at `b5e98e6`. Retrieve `validation/ic02-engine.patch` from
the engine branch `codex/cad-meshing-integration` at `71206f4` (SHA-256
`541384d24edf8340373d5bffe11679de1635d680a16c7130f0a5d4386cd5312c`).
Apply it with `git apply` in the disposable checkout and install that engine. The patch
contains the three changed modules in the active code path. It is included
only to reproduce this study. Applying it to a clean export was checked to
recreate the following files byte for byte.

| Module | SHA-256 |
|---|---|
| cad_contacts.py | 6208019e48a914c3558bde824af17d7f477f2b97273d5a2a9b6ddb9d28189ad8 |
| cad_projection.py | d4ba92b9689904993949e110a24cd7e5aac9dd2d2573d843242c8fd6d6547215 |
| cad_verification.py | 20f3d71582f0d33cf804178524da923c78a4e3e2cffda1155c85dfc4b3ca4324 |

The engine ran under Python 3.12.14 with the same native binary on both runs
(SHA-256 `5dcd7326ac8afa88e210309b18657f6225f21e4b33564b303c0123d6e8120f62`).
The external FreeCAD reader ran under Python 3.13.5. Later engine revisions
can give different outcomes, including different rejections during import.

## Reproduction

Run from the Benchmarks repository. Use a fresh directory, a trusted Debian
archive, and a Python environment with the benchmark CAD extra and the engine
revision under test. The external reference stage can be skipped by reusing the
committed `imports.jsonl` as `--prior` for the engine stage. That stage replaces
the earlier engine measurements and keeps the reference. The reference stage
below uses an already installed FreeCAD through the Debian system Python.
No FreeCAD dependency is added to the package.

```bash
set -eu
work=$(mktemp -d)
archive="$work/kicad.tar.xz"
curl -fL https://deb.debian.org/debian/pool/main/k/kicad-packages3d/kicad-packages3d_5.1.7.orig.tar.xz -o "$archive"
echo "a683efb048458541a49ac77d20eee955351abf5de19b0e92bdd345ea512e736e  $archive" | sha256sum -c -
tar xf "$archive" -C "$work" --wildcards '*.step'
root="$work/kicad-packages3d-5.1.7"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 -m tools.kicad_corpus reference "$root" "$work/reference.jsonl"
python -m tools.kicad_corpus engine "$root" "$work/imports.jsonl" --prior "$work/reference.jsonl"
python -m tools.kicad_corpus mesh "$root" "$work/meshes.jsonl" --prior "$work/imports.jsonl" --jobs 4 --count 1000
python -m tools.kicad_corpus report "$work/imports.jsonl" "$work/meshes.jsonl"
```

For the smaller sample use `--count 128 --jobs 3` on the original revision.
Run the report against archived data without FreeCAD, Gmsh or downloads.

```bash
python -m tools.kicad_corpus report results/kicad-step/imports.jsonl results/kicad-step/analytic.jsonl
```

To repeat the targeted check with the revised engine, use the same local
`root` and temporary `work` as above. The transient sample coordinates stay
outside the repository.

```bash
mkdir "$work/trim"
cp results/kicad-step/{meshes,analytic}.jsonl "$work/trim/"
python -m tools.kicad_trim extract "$root" "$work/samples.jsonl" --results "$work/trim"
PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 -m tools.kicad_trim trimmed "$root" "$work/samples.jsonl" --results "$work/trim"
```
