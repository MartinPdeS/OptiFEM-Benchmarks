# CAD profile sizing and quality trials

**980 of 989 eligible files (99.09%) passed at least once with a minimum
tetrahedron mean ratio of 0.01 or higher.** This retrospective figure
combines different settings, time budgets and guarded geometry repairs.
The frozen [IC02 primary run](../kicad-step/README.md) passed 855/989
(86.45%). A single production policy has yet to demonstrate 99%.

## How the count changed

| Stage | Files attempted | Additional distinct passes | Cumulative |
|---|---:|---:|---:|
| Original mesh and electrical test | 989 | 855 | 855 |
| [Earlier retries](../cad-integration/README.md) | 133 distinct | 74 | 929 |
| Profile and curvature trials | 60 | 41 | 970 |
| Second grid | 19 | 9 | 979 |
| TO-8-2 face sizing | 1 | 1 | 980 |

The cumulative column initially ignores the 0.01 quality floor. The
quality audit below checks a passing alternative for **each** affected
file before computing the final count. See [summary.json](summary.json)
for all outcomes. The nine outstanding files include four potentiometers
with failed boundary generation, three crystal packages that timed out,
a two-solid LED with inconsistent surface triangulation, and an inductor
whose parts meet at a point or edge. No bond is inferred.

Use the original IC02 limits on original inputs. Each region must match
volume within 1%, each face must match area within 2%, and sampled
deviation must be within one quarter of the original nominal spacing.
Each success includes a DC solve with interior unknowns, nodal error and
normalized current imbalance at most 10⁻⁸ and power error at most 1%.
The 500,000 cell cap and topology checks remain. Five quality retries
below use a preserved, repaired CAD reference and record both volumes.
These trials use sampled distances and leave exhaustive intersection
checking off. The new strict linear verification mode was tested separately.

The 60 and 19 case runs allow 60 seconds per attempt. Source STEP entity
types and prior errors select curvature counts, profile resolution and
bulk spacing. The choices were developed on this corpus. The last package
timed out even at 120 seconds with a one-interval profile. Its manually
selected face rule used tighter spacing on the small revolved patch and
separate cylinder targets. Under the same 120 second cap, 104,304 cells
passed with minimum ratio 0.02049, worst face error 1.175% and power
error 0.0516%. Wall times include startup on a shared host. No per-model
total time limit spans these experiments. Development probes are excluded.

## Quality accounting

* The 47 low-ratio primary passes were rerun with a 0.01 acceptance floor.
  Grading from narrow planar rims at a target size of 28 estimated widths
  recovered 29. A ratio of 16 and smaller bulk spacing recovered 15 more.
  Two further trials used half spacing, curvature 32 and 100 seconds.
  The earlier [flat-top LED](../cad-integration/led.json) used a guarded
  two-edge collapse. Together these 47 alternatives used 1,269,534 cells,
  up from 924,200 (37.4% more).
* Five additional files had only low-ratio passes among all prior and
  current recovery records. One inductor passed at half spacing. The four
  LEDs used short-edge collapse with spherical poles retained. Two passed
  with a 1 nm tolerance. The other two failed face preservation at 1 nm
  and passed with a smaller 0.2 nm limit. Each removed two trims. Surface
  count, type, area, center, bounds, remaining trims and volume are checked
  before meshing. This does not authorize removal of engineering features.
* The audit joins by SHA-256, checks the metrics of each pass, and
  verifies equality of the recovered file set and the set with at least
  one qualifying mesh. This floor is a diagnostic threshold. It does
  not guarantee high solver accuracy for other fields.

## External mechanical components

The independent [IC03 selection](../assembly-corpus/README.md) covered 19
files from multiple CAD ecosystems. Four of 14 eligible files passed the
primary protocol, all single solids. This follow-up used the public
file-based profile retry on both face-area rejections without the original
15 second deadline. The sprocket improved from 2.094% to 1.260% worst
face-area error. Component8 improved from 11.342% to 1.768%. Both passed
the DC test. The separate bonded door scenario in IC03 requires explicit
contact assumptions. These trials contribute nothing to the KiCad score.

## Reproduction

Use OptiFEM da7086c, Gmsh 4.15.2 and the IC02 and IC03 sources linked
above. The measurements were taken during development. Set root and
mechanical to their respective unpacked source directories. The two
follow-up commands process failures in the supplied records. Output paths
support resuming a matching hash prefix. Start with a fresh build directory.
Experimental results can vary with CPU contention. The final audit command
uses only committed measurements.

```sh
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p build/profile
cdout=build/profile
python -m tools.profile_trials "$root" "$cdout/trials.jsonl" --jobs 3
python -m tools.profile_trials "$root" "$cdout/trials-follow.jsonl" --jobs 2 --follow "$cdout/trials.jsonl"
python -m tools.profile_package "$root" > "$cdout/package.jsonl"
python -m tools.profile_trials "$root" "$cdout/quality.jsonl" --quality --jobs 2
python -m tools.profile_trials "$root" "$cdout/quality-follow.jsonl" --quality --jobs 2 --follow "$cdout/quality.jsonl"
python -m tools.profile_extras "$root" > "$cdout/quality-extra.jsonl"
python -m tools.profile_tail "$root" > "$cdout/tail.jsonl"
python -m tools.profile_tail "$root" "$cdout/tail.jsonl" > "$cdout/tail-follow.jsonl"
python -m tools.profile_external "$mechanical" > "$cdout/external.jsonl"
python -m tools.profile_audit
```
