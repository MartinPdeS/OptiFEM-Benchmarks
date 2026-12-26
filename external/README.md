# Independent solver comparisons

[Reproduce the reference run](https://github.com/MartinPdeS/OptiFEM-Benchmarks/actions/runs/51938402240) with the Independent solver checks workflow. The comparison scripts use OptiFEM 0.29.0 for the results below. Subsequent runs use the installed engine. Download the matching JSON and input files from the workflow artifacts. Solver versions for the Debian runs are in versions.txt.

| Observable | OptiFEM | Independent result | Relative difference |
|---|---:|---:|---:|
| Mean slab rise (K) | 0.666016 | FEniCSx 0.666594 | 0.0868% |
| Bragg band edge (fa/c) | 0.272848 | Meep 0.267725 | 1.913% |
| Axial extension (m) | 0.001 | CalculiX 0.001 | < 10⁻¹²% |
| Mean Joule heating rise (K) | 0.166504 | Elmer 0.166504 | < 10⁻⁶% |
| Mean cylinder drag coefficient | 1.78504 | OpenFOAM 1.58539 | **12.59%** |

These are comparisons of specific observables. The methods, resolutions and setup costs differ. No solver performance ranking follows from the table.

## What was matched

- FEniCSx solves the A03 internally heated slab with 96 intervals per side. OptiFEM uses 32. Both use a unit square, k = 2, q = 16, fixed end temperatures and insulating sides. The exact mean rise is 2/3 K.
- Meep evolves the antiperiodic equal-layer unit cell of A16 with relative permittivities 1 and 4. Harminv extracts the lowest resonance in the selected window. At 32 and 64 pixels per period the frequencies are 0.267740 and 0.267725. OptiFEM uses a Fourier cutoff of 3.
- CalculiX uses one eight-node brick with equivalent end loads. OptiFEM uses tetrahedra. The unit bar has zero Poisson ratio, 1 MPa modulus and 1 kPa axial traction. Constant strain is an exact patch test.
- Elmer solves coupled static current and heat conduction on a unit square. Both codes use 1 V, conductivity 4 S/m, thermal conductivity 2 W/(m K) and ends at 300 K. Mean temperature is integrated over the domain. The workflow compares 8, 16 and 32 intervals.
- OpenFOAM uses icoFoam and a body-fitted 1,920-cell mesh. The flow domain is 12 diameters long and six wide, periodic in the transverse direction, with the cylinder three diameters downstream. Re = 100. Drag is averaged over dimensionless times 19.2–32. OptiFEM's coarse lattice uses a stepped cylinder, an eddy-viscosity closure and a transverse startup pulse. The incompressible reference has a different startup and outlet. This is a diagnostic comparison, not a validated error estimate. The workflow checks completion and finite positive drag, with no numerical agreement gate.

| Lattice intervals per diameter | OptiFEM drag | Difference from OpenFOAM |
|---:|---:|---:|
| 6 | 1.94232 | 22.51% |
| 8 | 1.88444 | 18.86% |
| 10 | 1.78504 | 12.59% |

The five independent references run separately from the benchmark library and are excluded from its pass count. A successful workflow means the prescribed checks completed. It does not imply agreement for the wake.
