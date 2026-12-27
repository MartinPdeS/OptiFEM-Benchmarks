# Fitted sphere generation at one million cells

## Protocol S01

Run three draws per combination of 12, 26 and 56 subdivisions per axis and
1, 2 and 4 requested classification workers. Rotate worker order in each
round. Each draw uses a fresh process. As in M03, fit a sphere of radius
0.24 m at (0.46, 0.53, 0.52) m in a unit cube with default automatic
sizing. Set the native ceiling to 1,500,000 linear tetrahedra. Stop on
budget exhaustion. This cap limits cells, not bytes.

Before measurement, require at every level

* zero nonpositive signed cell volumes,
* absolute cube volume error ≤ 1e-10 m³,
* sphere volume error ≤ 5% relative to 4πr³/3,
* identical points, connectivity and material labels across worker counts
  and repeats at a given subdivision count.

At the finest level also require at least one million cells and sphere
volume error ≤ 0.5%. There is no speed threshold. These tests cover
generation and independent shape and volume checks. They exclude solving,
optimization, rendering, global overlap detection and explicit face matching.

## Reproduction

Use an engine checkout with the native `max_cells` option and a matching
Python package. The archived run used Linux, a shared four-CPU quota and
a 16 GiB memory limit. Record the C++ compiler used for the native build
in `CXX`. From the benchmark repository root, run

```sh
CXX=g++ python -m tools.scale_mesh --output build/scale-mesh.json
python -m pytest -q tests/test_scale_mesh.py
```

[Raw draws and environment](run.json) include process CPU and elapsed wall
nanoseconds. Generation timing covers the public `Sample.mesh` call,
including automatic sizing, fitting, local finite element matrices and
boundary construction. It excludes setup, Python startup and verification.
RSS covers the worker's entire lifetime including imports and verification.
Peak RSS is available on Linux and macOS.

The audit computes signed volumes from scalar triple products and unsigned
mean ratios 12(3V)^(2/3)/Σℓ² using all six edges. It uses blocks of 32,768
cells and retains one quality value per cell for percentiles. SHA-256 covers
the raw coordinate, connectivity and label buffers in that order. Agreement
is tested within this build and machine. Exact byte equality across platforms
is outside this protocol.

## Measurements

All six checks passed. Each grid had identical coordinate, connectivity
and material label digests across all nine draws. No nonpositive signed
volumes were detected.

| n | Nodes | Cells | Sphere volume error | q min | q p1 | q p5 | q median |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 12 | 7,114 | 32,989 | 1.8481% | 0.2025 | 0.4086 | 0.6485 | 0.8 |
| 26 | 20,487 | 109,592 | 0.9579% | 0.1359 | 0.4515 | 0.7443 | 0.756 |
| 56 | 189,083 | 1,073,760 | 0.2044% | 0.1303 | 0.5488 | 0.756 | 0.756 |

Times and throughput are medians of three independent draws. Brackets give
minimum and maximum generation wall time. RSS is the largest observed peak.

| n | Workers | Generation s | CPU s | Cells/s | Audit s | RSS MiB |
|---:|---:|---:|---:|---:|---:|---:|
| 12 | 1 | 0.112 [0.090, 0.123] | 0.111 | 295,696 | 0.049 | 46.2 |
| 12 | 2 | 0.119 [0.079, 0.119] | 0.109 | 277,036 | 0.047 | 46.2 |
| 12 | 4 | 0.085 [0.082, 0.089] | 0.087 | 386,692 | 0.044 | 46.2 |
| 26 | 1 | 0.171 [0.140, 0.172] | 0.171 | 642,331 | 0.075 | 72.4 |
| 26 | 2 | 0.288 [0.281, 0.370] | 0.290 | 380,974 | 0.095 | 72.4 |
| 26 | 4 | 0.170 [0.122, 0.459] | 0.168 | 645,985 | 0.068 | 72.4 |
| 56 | 1 | 2.621 [1.823, 3.096] | 2.616 | 409,731 | 0.716 | 407.5 |
| 56 | 2 | 1.943 [1.899, 2.997] | 1.957 | 552,670 | 0.667 | 407.6 |
| 56 | 4 | 2.204 [2.167, 2.570] | 2.291 | 487,085 | 0.806 | 411.4 |

Two workers had the lowest median time on the largest grid. The timing
ranges of all three worker counts overlap. Native workers cover field and
surface classification. Topology changes and other serial stages still
contribute to elapsed time. This sample on a shared host gives no reliable
general speedup factor.

The sphere's volume error decreased with finer spacing, while the minimum
mean ratio also fell. Small cut cells can remain even when the median
quality is stable. The finest volume error exceeds the aspirational 0.1%
geometry target. Five and ten million cells were outside this study's
1.5 million cell budget.

The benchmark revision recorded in the JSON is the base checkout on which
the new runner was developed. Use the runner committed with this archive
and the recorded engine revision to reproduce the measurements.
