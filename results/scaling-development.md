# Local solver measurements

26 December 2026 · Apple M3 · macOS arm64 · Python 3.13.7 · OptiFEM development checkout based on c9a781b

Each row compares a **fixed numerical problem**. The first table measures an entire scattering calculation. The second isolates six right-hand sides after factorization setup. The third times distributed solutions including communication. Compare columns within a table only. Other development jobs were active during the device and MPI runs. Repeat on an idle host before setting performance thresholds.

## Maxwell scattering

Median milliseconds over five warm solves with alternating order. A first-order 10 × 10 × 10 node box has 4,401 free edge unknowns. Each run required a residual at most 10⁻⁸ and agreement with the complex LU field at relative tolerance 10⁻⁶ and absolute tolerance 2 × 10⁻⁷.

| Workers | Direct LU | Automatic flexible GMRES | Matrix-free |
| ---: | ---: | ---: | ---: |
| 1 | 475.7 | **132.5** | 238.5 |
| 2 | 467.8 | **123.8** | 206.6 |
| 4 | 465.2 | **120.5** | 205.5 |

The one-worker median improved by a factor of 3.59 on this box. The development policy tries flexible GMRES on first-order scattering systems with 4,096–15,999 free unknowns. It retains LU fallback. The full range still needs a geometry and contrast sweep. See the [earlier timing and memory breakdown](optics-0.34.0/README.md#maxwell-performance).

## CPU and Metal

Six scalar diffusion-reaction loads, median warm time in milliseconds over three runs. All fields passed comparison with LDLᵀ at relative tolerance 10⁻⁸ and absolute tolerance 10⁻⁷. The CPU used double precision. Metal used mixed precision via MLX 0.32.5.

| Nodes | CPU · 1 worker | CPU · 4 workers | CPU · 6 workers | Metal |
| ---: | ---: | ---: | ---: | ---: |
| 512 | 3.1 | 1.4 | 1.4 | 40.4 |
| 3,375 | 56.0 | 19.9 | 19.6 | 85.0 |
| 13,824 | 352.2 | 154.2 | 127.0 | 285.0 |

At 13,824 nodes Metal beat one CPU worker. Six CPU workers finished in less than half the Metal time.

## MPI on a single Mac

A 20,736-tetrahedron manufactured problem ran with Open MPI 5.0.8 and mpi4py 4.1.2. The maximum absolute solution error was 1.22 × 10⁻¹¹ at each rank count. The test also exercised checkpoint recovery and rejection of an invalid partition.

| Ranks | Lower quartile (ms) | Median (ms) | Upper quartile (ms) |
| ---: | ---: | ---: | ---: |
| 1 | 85.4 | 96.4 | 98.8 |
| 2 | 65.1 | 80.0 | 85.0 |
| 4 | 50.4 | 70.5 | 109.1 |

The quartiles overlap substantially. Five warm runs on one host do not establish multi-node scaling.

## Repeat the measurements

Run from the OptiFEM source checkout with its native extension built, MLX and MPI installed. The scattering driver requires the development solver policy. The other drivers are in the baseline checkout.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python validation/scattering_policy.py
python validation/backends.py
for ranks in 1 2 4
do
  mpiexec -n "$ranks" python validation/distributed.py
done
```
