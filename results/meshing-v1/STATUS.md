# Mesh study · paired results

[Study protocol and reproduction](README.md)

* Baseline uses OptiFEM 0.35.0 at `e863072779dd96290b8308943a4f4a3254ba9c83`.
* Candidate uses OptiFEM 0.35.0 at `f950ee48fa3f0f3d1015bc53ce20ed3fd3d60605`.

## Validation

| Case | Gate | Before | After |
|---|---|---|---|
| M01 | orientation | ✅ | ✅ |
| M01 | incidence | ✅ | ✅ |
| M01 | measure | ✅ | ✅ |
| M01 | transfer | ✅ | ✅ |
| M01 | repeatability | ✅ | ✅ |
| M01 | solution | ✅ | ✅ |
| M02 | orientation | ❌ | ✅ |
| M02 | incidence | ✅ | ✅ |
| M02 | measure | ✅ | ✅ |
| M02 | transfer | ✅ | ✅ |
| M02 | repeatability | ✅ | ✅ |
| M02 | solution | ✅ | ✅ |
| M03 | orientation | ❌ | ✅ |
| M03 | incidence | ✅ | ✅ |
| M03 | measure | ✅ | ✅ |
| M03 | transfer | ✅ | ✅ |
| M03 | repeatability | ✅ | ✅ |
| M03 | solution | ✅ | ✅ |
| M03 | sphere volume | ✅ | ✅ |
| M03 | sampled radius | ✅ | ✅ |

Of 20 gates, 20 passed and 0 failed on the candidate. 0 changed from pass to fail. No inconclusive gates.

⚪ Isolated native fitting time and direct COMSOL comparisons remain unmeasured.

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
