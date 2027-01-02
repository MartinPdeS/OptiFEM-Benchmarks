# Validation results

**OptiFEM 0.39.7** · 2026-12-31 UTC · macOS-27.2.1-arm64-arm-64bit-Mach-O

**92 studies** · ✅ 92 passed

The run used 3 evaluations per level. Only selected studies appear below.

Each row covers one study across all its requested levels. The final error is the largest relative error on the last level. A study can fail a refinement check even when its final error meets the limit. An error means the run did not complete successfully.

## Analytical · 20/20 passed

| Result | ID | Study | Final error | Limit |
|---|---|---|---:|---:|
| ✅ Pass | A01 | Slab heat flux | 0% | 1e-06% |
| ✅ Pass | A02 | Convective wall rise | 4.652e-09% | 1e-06% |
| ✅ Pass | A03 | Internal heating · mean rise | 0.09766% | 0.2% |
| ✅ Pass | A04 | Box Poisson · peak | 0.08036% | 0.1% |
| ✅ Pass | A05 | Nonlinear heat capacity | 1.696e-11% | 0.0001% |
| ✅ Pass | A06 | Parallel plate field | 0% | 1e-06% |
| ✅ Pass | A07 | Layered capacitor charge | 4.308e-12% | 1e-06% |
| ✅ Pass | A08 | Resistor power | 0% | 1e-06% |
| ✅ Pass | A09 | Distributed current injection | 0.09766% | 0.2% |
| ✅ Pass | A10 | Electron equilibrium | 1.732e-12% | 1e-05% |
| ✅ Pass | A11 | Couette mean velocity | 1.332e-13% | 0.0001% |
| ✅ Pass | A12 | Square duct flow | 0.3165% | 0.5% |
| ✅ Pass | A13 | Logistic reaction | 0.001103% | 0.02% |
| ✅ Pass | A14 | Neo-Hookean bar extension | 3.753e-11% | 0.0001% |
| ✅ Pass | A15 | PEC guide · second mode | 0.3662% | 0.5% |
| ✅ Pass | A16 | Bragg X band edge | 1.915% | 2% |
| ✅ Pass | A17 | TEM transmission | 0.1197% | 0.5% |
| ✅ Pass | A18 | PEC cavity resonance | 0.3263% | 1.2% |
| ✅ Pass | A19 | Vacuum Bloch dispersion | 0.03135% | 0.6% |
| ✅ Pass | A20 | Optical diffusion · exit fluence | 0.03737% | 0.2% |

## Experimental · 3/3 passed

| Result | ID | Study | Final error | Limit |
|---|---|---|---:|---:|
| ✅ Pass | B01 | Partitioned cavity · five measured resonances | 4.974% | 5% |
| ✅ Pass | E01 | Microring spacing | 0.6897% | 2% |
| ✅ Pass | E02 | Acoustic tube · measured peak | 0.9077% | 1.5% |

## CAD · 10/10 passed

| Result | ID | Study | Final error | Limit |
|---|---|---|---:|---:|
| ✅ Pass | C01 | STEP · bored two-part conductor | 0.03077% | 0.8% |
| ✅ Pass | C02 | STEP · Round pin | 0.4878% | 0.8% |
| ✅ Pass | C03 | STEP · Annular sleeve | 0.4915% | 0.8% |
| ✅ Pass | C04 | STEP · Angle bracket | 0% | 0.8% |
| ✅ Pass | C05 | STEP · Box section | 0% | 0.8% |
| ✅ Pass | C06 | STEP · Open channel | 1.11e-14% | 0.8% |
| ✅ Pass | C07 | STEP · Four-port manifold | 0.1061% | 0.8% |
| ✅ Pass | C08 | STEP · Cooling fins | 1.11e-14% | 0.8% |
| ✅ Pass | C09 | STEP · I section | 1.11e-14% | 0.8% |
| ✅ Pass | C10 | STEP · Three-layer stack | 0% | 0.8% |

## Material holdout · 18/18 passed

| Result | ID | Study | Final error | Limit |
|---|---|---|---:|---:|
| ✅ Pass | E03 | Au · Johnson | 1.818% | 10% |
| ✅ Pass | E04 | Ag · Johnson | 0.6311% | 10% |
| ✅ Pass | E05 | Cu · Johnson | 3.389% | 10% |
| ✅ Pass | E06 | Fe · Johnson | 1.343% | 10% |
| ✅ Pass | E07 | Ni · Johnson | 0.6105% | 10% |
| ✅ Pass | E08 | Ti · Johnson | 0.6232% | 10% |
| ✅ Pass | E09 | Cr · Johnson | 2.439% | 10% |
| ✅ Pass | E10 | Co · Johnson | 0.3049% | 10% |
| ✅ Pass | E11 | Pd · Johnson | 0.4766% | 10% |
| ✅ Pass | E12 | Al · McPeak | 0.03408% | 10% |
| ✅ Pass | E13 | Si · Aspnes | 0.2194% | 10% |
| ✅ Pass | E14 | Ge · Aspnes | 5.694% | 10% |
| ✅ Pass | E15 | GaAs · Aspnes | 0.2558% | 10% |
| ✅ Pass | E16 | InP · Aspnes | 0.1844% | 10% |
| ✅ Pass | E17 | H2O · Hale | 0.03754% | 10% |
| ✅ Pass | E18 | ZnO · Querry | 2.07e-18% | 10% |
| ✅ Pass | E19 | SiC · Larruquert | 0.008875% | 10% |
| ✅ Pass | E20 | TiO2 · Siefke | 0.0008201% | 10% |

## Engineering · 10/10 passed

| Result | ID | Study | Final error | Limit |
|---|---|---|---:|---:|
| ✅ Pass | F01 | Photonic crystal cavity | 0.0257% | 0.3% |
| ✅ Pass | F02 | Thermally tuned microring | 0.0774% | 1% |
| ✅ Pass | F03 | Hydrodynamically focused flow cytometer | 0.002188% | 2% |
| ✅ Pass | F04 | Liquid-cooled electronic assembly | 0.1151% | 1% |
| ✅ Pass | F05 | Optical fiber with complex inclusions | 0.4099% | 5% |
| ✅ Pass | F06 | Dissimilar busbar joint | 5.551e-13% | 0.0001% |
| ✅ Pass | F07 | Frictionless compression pad | 0.0006454% | 0.02% |
| ✅ Pass | F08 | Transient thermal grating | 0.02574% | 0.2% |
| ✅ Pass | F09 | Closed acoustic calibration cell | 0.001077% | 0.1% |
| ✅ Pass | F10 | Film heater on a convective sink | 0.002015% | 0.1% |

## Multiphysics · 10/10 passed

| Result | ID | Study | Final error | Limit |
|---|---|---|---:|---:|
| ✅ Pass | M01 | Joule heating · mean rise | 0.09766% | 0.2% |
| ✅ Pass | M02 | Piezoelectric extension | 2.442e-13% | 1e-05% |
| ✅ Pass | M03 | Thermal expansion | 2.875e-12% | 0.0001% |
| ✅ Pass | M04 | Heated ring shift | 0.06918% | 0.4% |
| ✅ Pass | M05 | Thermo-optic switch | 0.1859% | 0.5% |
| ✅ Pass | M06 | Shear-flow tracer | 3.109e-13% | 0.0001% |
| ✅ Pass | M07 | Gravitational settling | 1.207e-10% | 1e-06% |
| ✅ Pass | M08 | Acoustic radiation force density | 0% | 1e-06% |
| ✅ Pass | M09 | Dielectrophoretic force density | 2.22e-14% | 0.0001% |
| ✅ Pass | M10 | Electrostatic carrier balance | 0.008138% | 0.1% |

## Precision photonics · 10/10 passed

| Result | ID | Study | Final error | Limit |
|---|---|---|---:|---:|
| ✅ Pass | P01 | Polarization splitting · inclusion fiber | 1.882% | 3% |
| ✅ Pass | P02 | Confinement loss · leaky slab | 0.0006165% | 0.3% |
| ✅ Pass | P03 | Waveguide dispersion · TE10 | 1.183e-08% | 0.001% |
| ✅ Pass | P04 | Resonance linewidth · all-pass ring | 0.1377% | 0.2% |
| ✅ Pass | P05 | Biaxial guide phase retardation | 2.154e-06% | 0.001% |
| ✅ Pass | P06 | Annular bend propagation | 4.244e-06% | 1e-05% |
| ✅ Pass | P07 | Absorbing waveguide | 1.603e-07% | 0.001% |
| ✅ Pass | P08 | Effective area of a confined mode | 2.712e-05% | 0.01% |
| ✅ Pass | P09 | Dielectric etalon reflection | 1.805% | 2% |
| ✅ Pass | P10 | Near-cutoff propagation | 4.458e-05% | 0.1% |

## Cross-solver · 11/11 passed

| Result | ID | Study | Final error | Limit |
|---|---|---|---:|---:|
| ✅ Pass | X01 | Fiber LP01 · PyFiberModes | 2.381e-06% | 5e-06% |
| ✅ Pass | X02 | Sphere · PyMieSim | 2.452% | 7% |
| ✅ Pass | X03 | Robin slab · MomentRT | 5.529e-12% | 1e-06% |
| ✅ Pass | X04 | Tetrahedron volume · Gmsh | 0% | 1e-07% |
| ✅ Pass | X05 | Convective heater · SciPy BVP | 0.04862% | 0.2% |
| ✅ Pass | X06 | Bimolecular decay · SciPy | 0.01221% | 0.1% |
| ✅ Pass | X07 | Vortex trajectory · SciPy | 0.01888% | 0.2% |
| ✅ Pass | X08 | MEMS equilibrium · SciPy | 1.11e-14% | 1e-06% |
| ✅ Pass | X09 | Acoustic cavity · SciPy | 0.03942% | 0.2% |
| ✅ Pass | X10 | Rectangular duct · SciPy | 0.1684% | 0.5% |
| ✅ Pass | X11 | Partitioned cavity · dual boundary elements | 2.457% | 4% |
