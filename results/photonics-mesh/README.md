# Photonic mesh qualification · PM01–PM06

## Study limits declared before evaluation

For each observable require all three finite, positive measurements, strictly
decreasing relative errors and final relative error at or below the listed
limit. Also require positive signed measures in the evaluated mesh. Record
all failed and nonmonotone rows. These are engineering checks on reduced
problems. The limits are independent of timing and do not certify devices.

| Case | Observable | Reference | Final limit |
|---|---|---|---:|
| PM01 | Scalar LP01 effective index | Step-index characteristic equation | 0.01% |
| PM02 | TE directional coupler transfer length (m) | Even/odd slab dispersion | 1% |
| PM03 | Annular cavity fundamental wavelength (m) | Cylindrical Bessel determinant | 0.5% |
| PM04 | Bilayer crystal first band frequency (Hz) | Bloch transfer trace | 0.2% |
| PM05 | Surface plasmon real effective index and attenuation index | Planar TM dispersion | 0.2%, 5% |
| PM06 | Thermally induced resonance shift (m) | Heated annular column | 1% |

## Measurements

All seven observables improved at both refinement steps and met the
declared error limits. All solved meshes had positive signed measures.
**Microring correction verified.** Engine 076fe07 needed a vertex
permutation on half of PM06's tetrahedra before solving. The [full rerun](corrected.json)
after engine fix e955e65 had zero negative cells in the raw meshes at all
18 levels. The original measurements below remain available for comparison.
The microring correction count fell from 240, 1,536 and 10,752 to zero
at the corresponding levels, with the three resonance shifts unchanged.

| Observable | Reference (SI) | Finest result | Coarse error | Middle error | Fine error | Last rate |
|---|---:|---:|---:|---:|---:|---:|
| PM01 | 1.4474669 | 1.4474627 | 0.00434% | 0.00116% | 0.00029% | 2.00 |
| PM02 | 8.1037731e-06 | 8.1018565e-06 | 0.37734% | 0.09455% | 0.02365% | 2.00 |
| PM03 | 2.0041307e-06 | 2.0007224e-06 | 2.67445% | 0.67803% | 0.17006% | 2.00 |
| PM04 | 1.0847739e+14 | 1.0849157e+14 | 0.20935% | 0.05228% | 0.01307% | 2.00 |
| PM05 real | 1.0539344 | 1.0541242 | 0.28667% | 0.07195% | 0.01800% | 2.00 |
| PM05 imaginary | 0.0029194635 | 0.0029204421 | 0.51371% | 0.13295% | 0.03352% | 1.99 |
| PM06 | 7.1226688e-10 | 7.1339611e-10 | 2.61667% | 0.64360% | 0.15854% | 2.02 |

Last rate is log₂(middle error / fine error) for nominal refinement
factors 1, 2 and 4. Each timing is one wall-clock measurement in ms for
geometry, setup, reference evaluation and solve combined. Diagnostics
and Python startup are excluded. The minimum quality uses the engine's
mean ratio. [Raw measurements](run.json) include node counts, quality
percentiles and input revisions.

| Case | Cells at 1 / 2 / 4 | Time ms at 1 / 2 / 4 | Finest minimum quality |
|---|---:|---:|---:|
| PM01 | 704 / 2,688 / 10,752 | 2.43 / 8.52 / 41.91 | 0.8512 |
| PM02 | 204 / 408 / 816 | 6.94 / 6.70 / 6.67 | 0.866 |
| PM03 | 512 / 2,048 / 8,192 | 3.05 / 9.02 / 27.09 | 0.8363 |
| PM04 | 72 / 288 / 1,152 | 2.71 / 9.08 / 565.96 | 0.8449 |
| PM05 | 160 / 320 / 640 | 10.73 / 56.14 / 435.28 | 0.6928 |
| PM06 | 480 / 3,072 / 21,504 | 3.41 / 12.54 / 153.73 | 0.2323 |

## Models and references

The wavelength in PM01, PM02 and PM05 is 1.55 µm. For PM02 and PM05
the transverse model ties the two rows of an aligned P1 triangle strip.
Its common thickness cancels from the generalized eigenproblem. OptiFEM
assembles the material-weighted mass and stiffness matrices. SciPy solves
these reduced pencils and the annular eigenproblem. The other cases use
OptiFEM solvers directly.

* **PM01** uses a 4.1 µm radius, 0.14 numerical aperture, cladding index
  1.444 and zero field at eight core radii. Compare with the infinite-cladding
  root u J₁(u)/J₀(u) = w K₁(w)/K₀(w), u² + w² = V². Increase the fiber
  mesh resolution from 4 to 16. The scalar weak-guidance model omits
  polarization and does not separate finite-box error.
* **PM02** has identical 400 nm slabs of index 2, separated by 300 nm in
  index 1.45. Impose zero field after 2 µm of padding on each side.
  Halve the 50 nm step twice. Compute transfer length λ/(2Δn) from the
  two guided indices. For the reference, propagate even and odd gap
  solutions through one slab and match to the field vanishing at the
  outer wall. This is a planar TE coupler.
* **PM03** uses an air annulus with conducting walls at 2 and 3 µm.
  Double the initial 4 radial and 64 angular intervals at each stage.
  Compare the lowest scalar Dirichlet eigenvalue k² with the first
  zero of J₀(ka)Y₀(kb) − Y₀(ka)J₀(kb). This tests an enclosed ring
  cavity. An open dielectric resonator would require radiation treatment.
* **PM04** uses a one-dimensional photonic crystal of period 600 nm.
  Equal layers of indices 1.45 and 2.1 occupy a periodic cell of height
  one fifth of the period. Start with 12 × 3 intervals and double both.
  Solve for a Bloch phase of 0.8π. The analytical reference equates
  half the bilayer transfer-matrix trace to cos(0.8π).
* **PM05** uses ε = −10 + 0.5i over 1 µm of metal and ε = 1 over 8 µm
  of air. Double 16 metal and 64 air intervals at each step. The TM
  magnetic field has natural boundary conditions on the outer walls.
  With k₀ = 2π/λ, solve (M − K[1/ε]/k₀²)h = n² M[1/ε]h. Require one
  mode with Re(n) > 1 and 0 < Im(n) < 0.1. Compare both components
  to √(εmetal/(1 + εmetal)). This is a single-frequency constitutive model.
* **PM06** heats the default OptiFEM microring core uniformly with
  100 µW. Use 16 sectors, one radial and three oxide intervals initially
  and double all three. Two vertical core intervals stay fixed. For the
  original 076fe07 engine, 240, 1,536 and 10,752 input cells respectively needed
  a swap of their first two vertices to normalize linear winding.
  No coordinates or material locations changed. Compare the FEM mean
  temperature with P(t_oxide/1.4 + t_core/390)/(2πR width) from a
  one-dimensional thermal column. Both temperatures use the same local
  phase-dispersion formula for resonance shift. This checks heat-induced
  tuning under a shared optical model and does not validate the dispersion
  law independently.

Near-second-order trends over these grids do not establish an asymptotic
rate or a general solver error bound. No commercial reference files were
used. The benchmark hash is the development base for this runner. Use
the runner committed alongside the archive with the recorded engine revision.

## Reproduce

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.photonics_mesh --output build/photonics-mesh.json
python -m pytest -q tests/test_photonics_mesh.py
```

A numerical gate failure returns exit code 1 after saving the results.
The separate raw orientation flag records winding corrections even when
the solved-grid gates pass.
