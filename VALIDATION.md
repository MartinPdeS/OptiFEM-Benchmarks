# What the development run establishes

For the newer 92-study run see the [0.39.7 baseline](results/engine-0.39.7/README.md). The historical record below retains its original protocol.

On 26 December 2026 the local engine passed 90 study criteria over 266
case and grid combinations with three repetitions each. The 798 evaluations
include reference computation. Repeated deterministic solutions measure
timing variation and reproducibility on this host. They are not independent
physical observations. See the [acceptance record](V1_READINESS.md) for
the environment, capacity measurements and instructions to repeat the run.

The [device data](results/engineering-development.csv) and
[photonics data](results/photonics-development.csv) include a row per output.
Time and memory are shared across outputs from the same evaluation. Avoid summing
these columns across observables. Keep the archived five-case baseline separate.
The development run used OptiFEM 0.33.0.dev0.

## A discrepancy hidden by the effective indices

F05 compares two effective indices for the same inclusion fiber. Both satisfy
the F05 tolerance on index excess, yet subtraction gives a polarization gap
that differs by about 28% between methods. A device designed for a target
phase delay depends on this gap. At fixed wavelength and length, relative
error in the gap transfers directly to relative error in phase delay.

P01 compares the gap directly. It uses curved interfaces and changes the
Cartesian reference to include subcell sampling. On the final level the
quadratic and cubic results were 0.000178981 and 0.000178983. The reference
was 0.000175676. The largest relative discrepancy was 1.8824%, within the
3% tolerance. The difference between orders was about 0.0013%. The changes
to both methods prevent attributing the improvement to either method alone.
An independent next test should refine the Cartesian reference while holding
the finite element mesh fixed, then reverse the procedure and vary the outer
window separately.

## Failures and limits

The direct dielectric etalon calculation P09 passed a 2% threshold. During
development the iterative calculation exhausted 2,400 iterations at
6 × 6 × 72 subdivisions. The separate automatic-policy regression
uses auxiliary GMRES with SciPy (76 steps, relative residual 9.08 × 10⁻⁹)
or direct LU without SciPy (1.34 × 10⁻¹³). At 8 × 8 × 96 the auxiliary
solve took 106 iterations. The original vertex-patch iteration remains
unsuitable for this example. Requesting it explicitly still reports
nonconvergence. The reference suite deliberately continues to use direct LU
for P09 so that the comparison protocol remains unchanged.

E01 and E02 use measurements from two devices. The remaining E cases assess
interpolation at withheld material samples. Treating them as 18 additional
device experiments would overstate validation. The synthetic contact, thermal,
acoustic and optical fixtures check specific equations and boundary conditions.
A passing assembly fixture says little about an unfamiliar CAD import.

## Run identity

- Protocol SHA-256 `290ee0b8f30fbd53922a494582b7047c7581586fda19dd92e49e17c91dd41121`
- Installed engine SHA-256 `2df199d91abedf13703344e06d6d00e089e56fb242104fb7a7c479df074cd07d`

A rebuild can change the binary digest. Run the qualification command against
the build that produced the report. Archive the digest and full JSON together.
