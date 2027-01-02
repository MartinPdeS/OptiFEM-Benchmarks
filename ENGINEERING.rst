Engineering comparisons
=======================

Historical five-case baseline
-----------------------------

The `interactive report <https://martinpdes.github.io/OptiFEM-Benchmarks/engineering/>`_
shows errors, time, peak memory and a profile or field for each study.
The `archived CSV <results/engineering-0.32.0.csv>`_ contains 99 observations
from 45 evaluations. All five problems are synthetic verification cases.
None uses COMSOL results or experimental data. A pass applies to the reported
observables under the stated assumptions.

==============================  =====================  ==================  ===========  ==============
Problem                         Finest prediction      Reference           Worst error  Last change
==============================  =====================  ==================  ===========  ==============
F01  Bragg cavity               1548.894 nm            1550 nm             0.0714%      0.0892%
F02  Heated microring           261.952 pm shift       261.381 pm shift    0.2186%      0.2755%
F03  Flow cytometer             17.1912 µm span        17.1909 µm span     0.00144%     2.1256%
F04  Liquid-cooled package      10.3255 K rise         10.3234 K rise      0.3190%      0.3994%
F05  Inclusion fiber            1.469560, 1.469413     1.469682, 1.469478  0.4099%      0.1674%
==============================  =====================  ==================  ===========  ==============

Worst error is the largest absolute relative difference across **all** outputs
and repeats on the last grid. For F04 it comes from the flow rate. F05 uses
index excess over 1.44. Last change compares the first predictions on grids
2 and 3, normalized by grid 2. It measures sensitivity rather than uncertainty.
The tracking agreement in F03 is much closer than the change in span under
refinement. The optical splitting in F05 differs by about 28% despite close
agreement in the individual indices.

Reproduce the archived comparison
--------------------------------

The commands below pin the historical reference engine. The live dashboard
runs engineering and library studies on the same selected release.
Use the engine version and source archive recorded with that dashboard
when reproducing a current run.

Use Python 3.13, Git and a C++17 compiler. Install Gmsh's shared libraries on
Linux (the Pages workflow lists the packages). In a clean environment at
the repository root or inside the downloaded source archive run

.. code-block:: bash

   python -m pip install numpy==2.2.6 scipy==1.16.2 gmsh==4.15.2
   python -m pip install "git+https://github.com/MartinPdeS/OptiFEM.git@2408f63f4a2c2fb528ec9af5453621a28a2d733c"
   python -m optifem_benchmarks --flagships --repeats 3 --output build/engineering

Open build/engineering/index.html locally. Replace --flagships with --case F04
to isolate a problem. The `implementation <optifem_benchmarks/flagships.py>`_
and `gates <optifem_benchmarks/cases.py>`_ define the protocol. Pass --effort
with measured setup minutes if available. The archive has no timed user study.

The current protocol uses five levels for nine devices and three for F03,
which uses every mesh in the pinned engine. The archived table above
retains the original three levels. Compare the final two levels in the
current report when checking sensitivity.

Each level runs in a fresh process with BLAS and OpenMP thread counts requested
at one. Wall time includes reference evaluation, mesh generation, solves and
extraction. Do not sum time or memory across observable rows of the same
evaluation. Peak RSS covers all repeats and imports in the worker. The
archived run used Python 3.13.7 on macOS. Machine-dependent timings are not
solver speed rankings. Inspect report.json for failed workers and diagnostics.
Numerical failures return a nonzero exit status after writing the report.

F01 · Photonic crystal cavity
-----------------------------

At normal incidence solve the scalar electric Helmholtz problem on a closed
one-dimensional dielectric stack. Starting at the left electric wall,
alternate 1.45 and 3.4 five times, insert a 3.4 half-wave defect and mirror the
stack. Each mirror layer has optical thickness 1550 nm / 4. Assemble OptiFEM
P1 stiffness and dielectric-weighted mass on a triangular strip and constrain
each column to one unknown. Use SciPy shift-invert near the design wavelength.

A quarter-wave layer interchanges an electric node and antinode. Each pair
returns a node, and the defect has a central antinode at exactly 1550 nm.
Use 4L intervals per quarter wave for L = 1 through 5. Require a central peak,
decreasing errors and final error below 0.3%. This verifies wavelength for a
closed defect. It does not measure leakage, Q or 3D slab confinement.

F02 · Thermally tuned microring
-------------------------------

A 5 µm radius silicon ring has width 450 nm, height 220 nm, gap 200 nm and
2 µm oxide. Fix the base temperature, insulate the other surfaces and apply
uniform core heating. Use thermal conductivities of 130 and 1.4 W/(m K).
Discretize 16L sectors, L radial intervals and 3L oxide intervals with
two intervals through the core. Solve the unit-power problem once. Constant
conductivity makes its thermal response linear.

Add 30 µW of heater power and a 120 µW optical pump 40 pm blue of the cold
resonance. Assume every lost watt becomes heat. Iterate the all-pass transfer
and core temperature with 50% relaxation until the update is below 1e-10 K.
A red shift reduces absorption on this branch. Fail after 100 iterations.
The independent root solve uses circulating power and the exact resistance
[d_oxide/k_oxide + d_core/(3 k_core)] / (2π R w), obtained by integrating the
axial temperature profile. Check mean rise and resonance shift against 1%
with decreasing errors. Both calculations assume the same linearized optical
dispersion. The annular core has no lateral heat spreading into the chip.
See `Bogaerts et al. on all-pass rings <https://www.photonics.intec.ugent.be/download/pub_3105.pdf#page=2>`_.

F03 · Hydrodynamically focused flow cytometer
---------------------------------------------

Use a 300 × 100 × 60 µm water cell with 2 nL/s each at the sample inlet and
two opposed side ports. Set density to 1000 kg/m³ and viscosity to 1 mPa s.
Ports extend from 37.5 to 112.5 µm. Release 27 passive tracers at x = 4 µm,
nine lateral positions from 25 to 75 µm and depths 20, 30 and 40 µm.
Measure first crossings at 225 µm. Use sheath_study levels 0 through 2
and 160L midpoint steps. The sample narrows from 50 µm to about 17 µm.

Check integrated outlet flux against 6 nL/s. Independently reconstruct
the piecewise linear velocity using sorted fractional coordinates in
each Cartesian brick. Integrate dt/dx = 1/u, dy/dx = v/u and dz/dx = w/u
with SciPy RK45 and at most 2 µm per step. Compare mean transit time and
lateral span. Missing crossings, reverse flow on a reference path or a final
discrepancy above 2% fail the test. The integration check shares the solved
velocity and cannot establish CFD accuracy. No inertia, diffusion or particle
interactions are modeled. The profile shows the reference trajectories' span.

F04 · Liquid-cooled electronic assembly
---------------------------------------

Construct a 4 × 4 mm silicon die and copper plate in OpenCASCADE via Gmsh,
0.5 and 1 mm thick. Tetrahedralize together at 800/L µm nominal size.
Apply a 1 K drop across the stack, insulating lateral boundaries and
2e-5 m² K/W contact resistance. Compare inverse reaction power against
the sum of layer and interface resistances divided by plan area.

For each of four parallel 1 × 0.5 mm passages solve fully developed axial
momentum with zero wall speed, viscosity 1 mPa s and a 5000 Pa/m pressure
gradient. The scalar Poisson operator uses a 16L × 8L triangular grid.
Compare flow Q with the first 201 odd harmonics of the rectangular-duct
`Fourier solution <https://homes.nano.aau.dk/lg/Lab-on-Chip2008_files/HenrikBruus_Microfluidics%20lectures.pdf#page=72>`_.
At 0.8 W use a prescribed 6000 W/(m² K) film over the plan area. Mean coolant
rise equals half the outlet rise at density 1000 kg/m³ and heat capacity
4180 J/(kg K). Compare chip rise, flow and resistance with decreasing
worst error and a final 1% limit. The reduced coupling excludes entrance
effects, local channel hot spots and temperature-dependent fluid properties.

F05 · Optical fiber with complex inclusions
-------------------------------------------

Use a square 12 µm PEC truncation, background index 1.44 and wavelength
1550 nm. Center a 1.49 core with semiaxes (2, 1.55) µm. Place index-1.40
ellipses at (±3.3, 0) and (0, ±2.7) µm with semiaxes (0.62, 1.1) and
(1, 0.55) µm respectively. Use L = 1, 1.5, 2, 2.5 and 3.
The report labels the horizontal axis with the reference interval count
36L. Use fitted triangles with background and boundary
spacings 1.1/L and 0.42/L µm. Target index 1.49 in the full-vector solver.

Independently sample the analytic ellipses on a 36L × 36L staggered grid.
Place normal magnetic components on faces, divergence at cell centers
and axial curl on interior corners. Set wall-normal magnetic field to zero.
Solve the transverse magnetic eigenproblem with SciPy, sort both pairs by
decreasing index and subtract the host index before scoring. The uniform
box test checks both polarizations against the discrete and continuum TE
spectra. Require FEM residuals below 1e-7 and final discrepancy within 5%
of index excess. Grid staircasing can change the reference nonmonotonically.
These two modes do not establish open-fiber attenuation or beat length.


Additional development fixtures
-------------------------------

Run ``python -m optifem_benchmarks --flagships`` to include the following
five cases alongside the historical five. Each uses levels 1 through 5.

* F06 applies 1 mV across 100 and 200 µm conductors joined over a
  200 µm square. Check current against series resistance, including the
  specific interface resistance. Uniform current is a patch test.
* F07 closes a frictionless two-layer pad by 100 nm. Compare with the
  series compliance using Young moduli of 2 and 4 GPa. Poisson ratios
  vanish. This test assumes full contact throughout compression.
* F08 diffuses a half-cosine temperature perturbation on an insulated
  1 mm strip. Its amplitude after 0.1 s is 10 exp(−π²/10) K. Space and
  time refine together, so the table reports combined sensitivity.
* F09 predicts normalized pressure at the rigid end of a 1 m duct driven
  at 50 Hz. The plane-wave solution is the reciprocal cosine of the
  wavenumber times the length. The walls are lossless.
* F10 drives a film heater at 1 V. The reference rise equals the volumetric
  Joule power density times H/h + H²/(3k) for thickness H, surface
  conductance h and conductivity k. Only the lower surface is cooled.

The numerical limits and physical inputs are in ``cases.py`` and
``devices.py``. These fixtures are synthetic and provide no experimental
uncertainty estimate.
