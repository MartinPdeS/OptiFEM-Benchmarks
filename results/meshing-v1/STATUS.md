# Mesh study · paired results

[Study protocol and reproduction](README.md)

* Baseline uses OptiFEM 0.35.0 at `e863072779dd96290b8308943a4f4a3254ba9c83`.
* Candidate uses OptiFEM 0.35.0 at `f950ee48fa3f0f3d1015bc53ce20ed3fd3d60605`.

## Validation

Counts and absolute measure errors show the worst grid. Solution errors compare the coarsest and finest grids. Sphere errors use the finest background grid.

| Case | Gate | Target | Before | After |
|---|---|---|---:|---:|
| M01 | orientation | 0 nonpositive cells | ✅ 0 | ✅ 0 |
| M01 | incidence | 0 defects | ✅ 0 | ✅ 0 |
| M01 | measure | ≤ 1e-10 m² | ✅ 4.44e-16 | ✅ 4.44e-16 |
| M01 | transfer | ≤ 1e-10 m² | ✅ 2.22e-16 | ✅ 2.22e-16 |
| M01 | repeatability | 0 inconsistent levels | ✅ 0 | ✅ 0 |
| M01 | solution | decreases to ≤ 3% | ✅ 1.334% → 0.020% | ✅ 1.334% → 0.020% |
| M02 | orientation | 0 nonpositive cells | ❌ 5184 | ✅ 0 |
| M02 | incidence | 0 defects | ✅ 0 | ✅ 0 |
| M02 | measure | ≤ 1e-10 m³ | ✅ 6.66e-16 | ✅ 6.66e-16 |
| M02 | transfer | ≤ 1e-10 m³ | ✅ 1.42e-13 | ✅ 1.42e-13 |
| M02 | repeatability | 0 inconsistent levels | ✅ 0 | ✅ 0 |
| M02 | solution | decreases to ≤ 3% | ✅ 5.740% → 0.646% | ✅ 5.740% → 0.646% |
| M03 | orientation | 0 nonpositive cells | ❌ 16499 | ✅ 0 |
| M03 | incidence | 0 defects | ✅ 0 | ✅ 0 |
| M03 | measure | ≤ 1e-10 m³ | ✅ 8.88e-16 | ✅ 8.88e-16 |
| M03 | transfer | ≤ 1e-10 m³ | ✅ 3.85e-14 | ✅ 4.29e-14 |
| M03 | repeatability | 0 inconsistent levels | ✅ 0 | ✅ 0 |
| M03 | solution | decreases to ≤ 3% | ✅ 2.032% → 0.549% | ✅ 2.032% → 0.549% |
| M03 | sphere volume | ≤ 5% | ✅ 1.848% | ✅ 1.848% |
| M03 | sampled radius | ≤ 0.012 m | ✅ 0.0042704 | ✅ 0.0042704 |

Of 20 gates, 20 passed and 0 failed on the candidate. 0 changed from pass to fail. No inconclusive gates.

See the [native stage profile](README.md#native-stage-profile-and-final-rerun) for fitting and labeling costs. ⚪ Direct COMSOL comparison remains untested.

## Finest grids

Mesh generation in ms shows the median [min, max]. RSS in MiB covers the entire worker.

| Case | Run | Nodes | Cells | Nonpositive | q min | q p1 | q p5 | q p50 | Mesh ms | RSS | RMS error |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| M01 | Before | 4225 | 8192 | 0 | 0.866 | 0.866 | 0.866 | 0.866 | 12.886 [9.461, 14.943] | 43.5 | 0.0198% |
| M01 | After | 4225 | 8192 | 0 | 0.866 | 0.866 | 0.866 | 0.866 | 43.967 [35.414, 46.306] | 43.2 | 0.0198% |
| M02 | Before | 2197 | 10368 | 5184 | 0.756 | 0.756 | 0.756 | 0.756 | 26.568 [22.538, 57.954] | 50.1 | 0.6460% |
| M02 | After | 2197 | 10368 | 0 | 0.756 | 0.756 | 0.756 | 0.756 | 24.810 [21.113, 33.201] | 51.2 | 0.6460% |
| M03 | Before | 7114 | 32989 | 16499 | 0.2025 | 0.4086 | 0.6485 | 0.8 | 56.258 [53.777, 56.935] | 159.2 | 0.5486% |
| M03 | After | 7114 | 32989 | 0 | 0.2025 | 0.4086 | 0.6485 | 0.8 | 453.804 [295.946, 514.686] | 159.2 | 0.5486% |

## Stage medians at the finest grids

Each column uses milliseconds. Geometry setup is separate from mesh generation. On M03 the mesh timer includes fitting. The shared machine had variable background load, so timing differences cannot establish a speedup.

| Case | Run | Setup | Mesh | Audit | Refine | Optimize | Assembly | Solve |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| M01 | Before | 0.000797 | 12.89 | 99.68 | 15.72 | 50.65 | 12.85 | 76.85 |
| M01 | After | 0.001265 | 43.97 | 190.3 | 24.74 | 61.74 | 17.92 | 146.2 |
| M02 | Before | 0.06466 | 26.57 | 281.2 | 84.56 | 244.8 | 11.05 | 286.7 |
| M02 | After | 0.0598 | 24.81 | 140.1 | 44.03 | 90.81 | 24.45 | 104.4 |
| M03 | Before | 0.1273 | 56.26 | 184.1 | 55 | 160 | 38.27 | 914.3 |
| M03 | After | 0.229 | 453.8 | 1179 | 478.6 | 1530 | 341.9 | 8455 |

## Candidate convergence

Observed rate uses requested spacing h = 1/n and relative nodal RMS. Local sphere sizing can change the actual spacing.

| Case | n | Cells | RMS (K) | Relative RMS | Rate | Sphere volume error | Radius error (m) |
|---|---:|---:|---:|---:|---:|---:|---:|
| M01 | 8 | 128 | 0.009942 | 1.3339% | — | — | — |
| M01 | 16 | 512 | 0.002378 | 0.3268% | 2.03 | — | — |
| M01 | 32 | 2048 | 0.0005749 | 0.0801% | 2.03 | — | — |
| M01 | 64 | 8192 | 0.000141 | 0.0198% | 2.02 | — | — |
| M02 | 4 | 384 | 0.04446 | 5.7401% | — | — | — |
| M02 | 6 | 1296 | 0.01985 | 2.6263% | 1.93 | — | — |
| M02 | 8 | 3072 | 0.011 | 1.4764% | 2.00 | — | — |
| M02 | 12 | 10368 | 0.004741 | 0.6460% | 2.04 | — | — |
| M03 | 4 | 21645 | 0.01015 | 2.0317% | — | 1.087% | 0.0024351 |
| M03 | 6 | 16967 | 0.009058 | 1.5734% | 0.63 | 1.848% | 0.0042704 |
| M03 | 8 | 28579 | 0.006271 | 1.1226% | 1.17 | 1.087% | 0.0024351 |
| M03 | 12 | 32989 | 0.003574 | 0.5486% | 1.77 | 1.848% | 0.0042704 |
