# Five Studio studies

[All 92 validation cases](../../STATUS.md) · [Repeated measurements](trials.json) · [Capacity measurements](million.jsonl)

**5 of 5 default studies passed all 18 checks in each of three runs.** These development examples are separate from the 92-case suite. They test selected observables and model assumptions. None of the five includes a physical device measurement.

| Study | Finest result | Median seconds | Downloads |
|---|---|---:|---|
| ✅ Thermally tuned phase shifter | Phase shift · 0.0324564 rad | 0.1891 | [HTML](phase.html) · [CSV](phase.csv) · [JSON](phase.json) · [PY](phase.py) |
| ✅ Wavelength splitter | Mean routed power · 84.8981 % | 0.8847 | [HTML](router.html) · [CSV](router.csv) · [JSON](router.json) · [PY](router.py) |
| ✅ Optical fiber taper | Excess phase · 24.9898 rad | 0.3535 | [HTML](taper.html) · [CSV](taper.csv) · [JSON](taper.json) · [PY](taper.py) |
| ✅ Laser-heated nanoparticle | Surface rise · 4.02265 K | 0.001162 | [HTML](particle.html) · [CSV](particle.csv) · [JSON](particle.json) · [PY](particle.py) |
| ✅ Flow cytometer | Pressure drop · 1.14565 Pa | 2.663 | [HTML](flow.html) · [CSV](flow.csv) · [JSON](flow.json) · [PY](flow.py) |

Download an HTML file and open it locally to inspect the profile and refinement history. CSV contains the grid sequence, JSON contains the full first run and each Python script replays a study.

## Where the result is most sensitive

The splitter routed **90.10%** at 920 nm to mode 1 and **79.70%** at 1100 nm to mode 2. A separate 97 × 65 finite-difference calculation yielded 88.82% and 79.98%. The largest grid change was 4.86 percentage points against a limit of 5. Treat tighter performance requirements as unresolved until the mesh is refined further.

**❌ Deliberate failure** · [Flow at a 1% target](strict-flow.json) produces the same pressure drop as the default. Its last two changes are 1.36% and 2.61%. Only mesh stability fails. The three other checks still pass.

## Every default check

The last two grid changes are compared using the larger magnitude. Percentages use the finer result as denominator. For the splitter, pp means absolute percentage points and each channel is checked separately. A zero limit denotes a condition that must hold, with 0 for success and 1 for failure. Decisions use unrounded values.

| Status | Study | Check | Observed | Limit | Unit |
|:---:|---|---|---:|---:|---|
| ✅ | Thermally tuned phase shifter | Uniform heating · exact mean | 0.043403 | 0.2 | % |
| ✅ | Thermally tuned phase shifter | Heat balance | 2.82e-12 | 0.001 | % |
| ✅ | Thermally tuned phase shifter | Linear residual | 6.264e-18 | 1e-08 |  |
| ✅ | Thermally tuned phase shifter | Last two grid changes | 0.51526 | 2 | % |
| ✅ | Wavelength splitter | Seed gradient audit | 0 | 0 |  |
| ✅ | Wavelength splitter | Independent port calculation | 1.2784 | 5 | pp |
| ✅ | Wavelength splitter | Lossless port balance | 3.4417e-13 | 0.01 | pp |
| ✅ | Wavelength splitter | Last two grid changes | 4.8629 | 5 | pp |
| ✅ | Optical fiber taper | Infinite-cladding LP01 | 5.585e-08 | 1e-05 | index |
| ✅ | Optical fiber taper | Guided sections | 0 | 0 |  |
| ✅ | Optical fiber taper | Last two grid changes | 0.03225 | 1 | % |
| ✅ | Laser-heated nanoparticle | Infinite-water conduction | 0.082234 | 0.2 | % |
| ✅ | Laser-heated nanoparticle | Passive heat source | 0 | 0 |  |
| ✅ | Laser-heated nanoparticle | Last two grid changes | 0.96611 | 2 | % |
| ✅ | Flow cytometer | Rayleigh limit · 10 nm control | 0.1492 | 1 | % |
| ✅ | Flow cytometer | Flow balance | 3.4173e-11 | 1 | % |
| ✅ | Flow cytometer | Missed crossings | 0 | 0 |  |
| ✅ | Flow cytometer | Last two grid changes | 2.613 | 5 | % |

## What the checks cover

- **Thermally tuned phase shifter** · One 20 µm interferometer arm with fixed-temperature contacts. Joule heating drives thermal expansion and first-order optical phase. The analytical mean checks heat conduction. The uniform optical mode neglects photoelasticity. Axial Richardson correction uses only this refinement direction and excludes physical uncertainty.
- **Wavelength splitter** · A filtered, continuous dielectric routes 920 nm and 1100 nm to different modes under ±0.03 material offsets. Verification freezes the nominal layout and checks both channels individually. Power errors are percentage points. A density filter cannot guarantee printable features.
- **Optical fiber taper** · Scalar weak guidance at 1550 nm. Seven local modes give accumulated phase above the cladding phase. The reference solves the Bessel dispersion equation. This radial study assumes adiabatic propagation and does not estimate radiation loss.
- **Laser-heated nanoparticle** · 15 nm radius at 532 nm in water. A radiation-corrected dipole supplies absorbed power. The exact spherical conduction reference checks the heat integral only. One laboratory call times all radial grids together. Radial Richardson correction uses only this refinement direction and excludes physical uncertainty.
- **Flow cytometer** · 27 passive tracers, 1 µm diameter optical spheres, 488 nm illumination. The independent small-sphere reference checks the optical limit. Flow balance checks conservation. Neither measures pressure accuracy.

## One million tetrahedra

Three fresh processes solved DC conduction and Joule heating on **1,022,208 tetrahedra** with 180,225 nodes. Median peak process memory was **1.02 GiB**. The matrix-free thermal stage took the most time. Its timing includes source transfer and solving.

| Stage | Median seconds |
|---|---:|
| Mesh creation | 0.547 |
| DC setup and AMG solve | 1.198 |
| Heat transfer and matrix-free solution | 4.235 |

✅ On a homogeneous 1 × 0.5 × 0.5 m bar with 1 V across the ends, electrical dissipation and extracted heat both matched 0.5 W within a relative tolerance of 10⁻⁶. Temperature at the nodes agreed with x(1 − x) K for x in metres within 10⁻³ K. This particular quadratic has exceptionally small nodal error. The test measures capacity on a regular grid.

### Where the time went

In [three additional profiled runs](profile.jsonl), the matrix-free linear solve took **3.642 s** of the **3.745 s** median thermal solve. Moving the Joule heat source between solvers took another 0.0042 s. The linear solve is the first place to investigate speedups for this mesh.

| Median seconds | Outside solver callback | Callback setup | Linear solve |
|---|---:|---:|---:|
| DC with AMG | 0.053 | 0.402 | 0.733 |
| Matrix-free thermal | 0.093 | 0.010 | 3.642 |

The [profiling script](../../tools/profile_million.py) times the constrained solver callback using cProfile. Work outside the callback includes assembly, field recovery and diagnostics. Column medians need not sum to the median total. These runs exclude mesh creation and boundary setup. Run `python -m tools.profile_million` from the benchmark checkout with the paired engine.

## Reproduce the protocol

Local development sources based on OptiFEM 0.34.0 (c9a781b8) and Studio 0.28.0 (c0e6999) included additional uncommitted changes. Released packages with those labels cannot reproduce these results by themselves. The paired checkouts need OptiFEM.engineering and optifem_studio.flagships.

Apple M3, macOS, Python 3.13.7, OMP_NUM_THREADS=1 and OPENBLAS_NUM_THREADS=1. Each suite ran in a new interpreter in table order. Timings exclude interpreter startup and file export. Other checks were running on the host. These measurements describe this host and workload.

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
for run in 1 2 3
do
    python -m optifem_studio.flagships all --output "build/run-$run"
done
python -m optifem_studio.flagships flow --target 1 --output build/strict
# From the paired OptiFEM checkout
for run in 1 2 3
do
    python validation/million_coupled.py
done
~~~
