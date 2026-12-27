# IC01 diagnostic replay and failure inventory

This audit uses the archived [primary run](run.json), [bond declarations](bonds.json),
[longer replays](extended.json), [curvature retries](../physics-goals/fit.json)
and [spline work](../physics-goals/poles.json). No new FEM solve was run for
this inventory. Keep the ten generic controls separate.

## Which files reached a patch solve?

Seven of 31 component files passed the original protocol. Six more reached
a passing result in separate experiments. The 13 distinct passing records
have positive cell and free-node counts and minimum mean ratio, absolute
relative power error at most 1% when recomputed from power and reference,
imbalance at most 1e-8 and maximum nodal error at most 1e-8 V. For the two
curvature retries the archive stores filenames only. The original runner
checks hashes before fitting. Other follow-up hashes match the primary run.
Pooling these results would mix protocols and overstate first-pass reliability.

| Extra passing case | Changed condition | Minimum mean ratio |
|---|---|---:|
| MODERN_Cooker_1_opened | Explicit bond | 0.06258 |
| MODERN_Exhaust_1 | Explicit bonds | 0.000141 |
| MODERN_Refrigerator_1 | Explicit bond | 0.00586 |
| Schenkel | 60 s limit | 0.00157 |
| Pump_Nut | 60 segments per circle | 0.00142 |
| screw | 30 segments per circle | 0.31028 |

Four minima fall below 0.01. Use that threshold for triage only. A linear
patch test can pass even with poorly shaped tetrahedra. Inspect the cells,
location relative to material interfaces and conditioning before reuse.

## Remaining 18 components

| Count | Files | Next check |
|---:|---|---|
| 5 | Room, asahi, fuse, hammer, wing | Reader returned no volume. Verify intended dimensionality before considering sewing. |
| 1 | Axis_of_bearing | Reproduce reader failure on a second OCCT version. |
| 2 | Bottom, CrankArm | Inspect single-incidence edges on their own trim curves. |
| 2 | Motor-c, MODERN_Sink_1_opened | Resolve reported overlaps before bonding. |
| 5 | Top, MODERN_Chair_1, MODERN_Cooker_1, MODERN_Refrigerator_1_opened, MODERN_Sink_1 | Sample the mesh-stage timeout. Top reached meshing only with the spline check. |
| 2 | bottle, linkrods | Longer runs missed the 2% face area gate at 3.53% and 2.329%. Inspect local curvature. |
| 1 | Pump_TopCover | Investigate projection and face association first. The sampled deviation was 0.199991 m against a 0.009863 m limit, over 20 times the limit. The cause is unconfirmed. |

## Collect fresh evidence

Use a development engine with the checked CAD API and the original IC01
data packages. Run from the repository root in an isolated environment.
The diagnostic runner needs the installed OCCT corpus and checks each
selected input against its archived SHA-256. It calls the original IC01
inspection worker without assumed bonds. Start with one previously
successful input as a control.

~~~sh
python -m pytest -q tests/test_profile_industrial_cad.py
python -m tools.profile_industrial_cad MODERN_MVCooker_1.brep Pump_TopCover.brep Top.brep --timeout 90 --interval 1 > profile.jsonl
~~~

With no names, the runner selects the 24 primary component non-passes.
Each JSON line records one isolated run, its original stage, terminal
status, elapsed time and sampled stacks. A timeout preserves the last
atomic stage and available stack samples. The leftmost frame is the
innermost Python call. The sampler uses the last listed thread and retains
at most eight frames per stack. Native kernels appear at the calling Python
frame. Sampling includes imports and may miss short operations. Empty
samples are inconclusive. Serial execution and sampling overhead make
these diagnostic timings unsuitable for primary performance claims.
Rerun the uninstrumented IC01 protocol for comparisons.

## Focused replay on the integration branch

The [three recorded runs](diagnostic-replay.json) used engine b5e98e6,
one-second sampling and a 20-second limit per file. Use the command above
with `--timeout 20` to reproduce them. All 12 focused tests in
test_profile_industrial_cad.py and test_industrial_cad.py passed.

* MODERN_MVCooker_1 passed before the first sample.
* Pump_TopCover failed the geometric fit. Eight of ten samples were in
  Gmsh getClosestPoint during surface verification and two in generate.
* Top reached the timeout. Sixteen of nineteen samples were in generate.

These samples locate time spent in the workers. They do not establish the
cause of the deviation or change the primary qualification count.
