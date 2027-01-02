OptiFEM Benchmarks
==================

**Validation results** · `0.39.7 baseline and performance <results/engine-0.39.7/README.md>`_ · `All 92 checks <STATUS.md>`_ · `Interactive library <https://martinpdes.github.io/OptiFEM-Benchmarks/>`_

**Industrial CAD** · `Profile sizing and quality <results/profile-trials/README.md>`_ · `External mechanical assemblies <results/assembly-corpus/README.md>`_ · `1,000 STEP files <results/kicad-step/README.md>`_ · `Recovery and quality audit <results/cad-integration/README.md>`_

**Mechanical qualification and scaling** · `Mechanical STEP holdout <results/mechanical-holdout/README.md>`_ · `Tensor refinement and harmonic field <results/mesh-scaling/README.md>`_

**Meshing** · `Square, cube and fitted sphere study <results/meshing-v1/README.md>`_ · `Paired results <results/meshing-v1/STATUS.md>`_

**Curved geometry** · `Conducting sphere study <results/verified-sphere/README.md>`_

**Physics and CAD** · `Resonance, heat transfer and CAD follow-ups <results/physics-goals/README.md>`_ · `External CAD qualification <results/industrial-cad/README.md>`_

**CAD reliability** · `STEP and BREP import studies <results/cad-import/README.md>`_ · `28 FreeCAD component files <results/external-step/README.md>`_ · `Local sliver repair <results/quality-repair/README.md>`_

**Engineering studies** · `Adaptive refinement cost <results/refinement-cost/README.md>`_ · `100 nm CAD gap <results/cad-gap/README.md>`_

**Adaptive meshing** · `Localized heating <results/thermal-adapt/README.md>`_ · `Million-cell scaling <results/scale-mesh/README.md>`_

**Qualification** · `Ten million tetrahedra <results/scale-large/README.md>`_ · `Mixed cells <results/hybrid/README.md>`_ · `Six photonics cases <results/photonics-mesh/README.md>`_ · `Bonded assemblies and quadratic fields <results/assembly-order/README.md>`_ · `Backend study <results/hybrid-backends/README.md>`_

**Mesh exchange** · `Compare a COMSOL MPHTXT export with OptiFEM <COMSOL_MESH.md>`_

**Studio** · `Five device studies and a million-cell performance test <results/studio-flagships/README.md>`_

The `paired development wheel <results/wheel-development/README.md>`_ run covered 276 grid levels and 828 evaluations.
Open the checklist for ✅ passes and ❌ failures or execution errors.
Each row gives the measured final error and the study limit. In the
interactive library, select **Issues** to isolate unsuccessful studies.
The library and the full checklist may cover different engine versions
and study selections.

Run reproducible accuracy and performance studies against a separately installed
OptiFEM engine. The suite uses its public API. The baseline cases adapt work in
OptiFEM v0.29.0 validation/ and tests/ under the MIT license. These are internal
verification studies with explicit references, not independent certification.

Read the `CPU, Metal and MPI measurements <results/scaling-development.md>`_ for warm timing distributions.
See the `v1 qualification checklist <V1_READINESS.md>`_ for release evidence,
capacity measurements and remaining work. Read the
`development validation report <VALIDATION.md>`_ for the 90-case run,
`ten engineering cases <results/engineering-development.csv>`_,
`ten photonics cases <results/photonics-development.csv>`_ and the
`release rehearsal <LAUNCH.md>`_.

Optical benchmarks · OptiFEM 0.34.0
----------------------------------

Read the `illustrated optical report <results/optics-0.34.0/README.md>`_
for 20 guided-mode comparisons with SuPyMode, six sphere meshes against
PyMieSim and six Maxwell solver profiles. The report includes raw SI data,
reproduction scripts and cases where a finer mesh increased the discrepancy.

Engineering comparisons
-----------------------

Explore the `five engineering studies <https://martinpdes.github.io/OptiFEM-Benchmarks/engineering/>`_
or read the `protocol and reference results <ENGINEERING.rst>`_. The
`archived CSV <results/engineering-0.32.0.csv>`_ covers a photonic crystal
cavity, heated microring, flow cytometer, liquid-cooled assembly and
microstructured fiber. Use OptiFEM 0.32 and the CAD extra for this set.

Quick start
-----------

Use Python 3.12 or later and an environment with OptiFEM 0.29.0 or newer.

.. code-block:: console

   python -m pip install -e ".[testing]"
   make check
   python -m optifem_benchmarks --output build/current

Open ``build/current/STATUS.md`` for a text checklist of selected studies,
``build/current/index.html`` for interactive details or ``build/current/report.json``
for the underlying data.
To select studies, repeat --case. Optional dependencies stay outside the engine.

.. code-block:: console

   python -m optifem_benchmarks --case A12 --case E02
   python -m pip install -e ".[cad,comparison]"
   python -m optifem_benchmarks --library --output build/library
   # With the engine from ENGINEERING.rst
   python -m optifem_benchmarks --flagships --output build/engineering
   python -m optifem_benchmarks --photonics --output build/photonics
   python -m optifem_benchmarks --all --output build/full

Interpreting a new run
----------------------

The engineering comparisons and the historical library run against the same
selected release. Before publication the workflow checks both reports for
matching engine content, protocol, environment, case IDs and level schedules.
Numerical failures remain visible in complete reports and fail the workflow.

Run ``make full`` to reuse a local Matplotlib font cache across isolated
workers. An explicit MPLCONFIGDIR takes precedence. The dashboard lists
passing studies that consume at least 90% of the final error allowance
for cross-platform review. Their thresholds and status stay unchanged.

Open **Most expensive refinement levels** or download ``performance.csv``.
Each row records first, median, minimum, maximum and total measured seconds
alongside peak process bytes, study status and worst relative error.
The final repetition can include field capture. Timing includes reference
solvers and excludes process startup. A missing measurement has an empty
time cell. Compare like hardware, versions, protocols and thread settings.

Refinement curves
-----------------

The 70-study library now requests 441 levels. Across the 92-study
catalog, 88 studies use five to seven levels. Every point comes from a
separate evaluation at the displayed setting. Repeats at one setting
contribute to the same point. Open a card and choose error, time or memory.
Hover over a marker for its value or read the table below the plot.
The horizontal positions follow the numeric levels. Missing measurements
leave gaps.

A16 uses the three Fourier cutoffs supported by the solver. F03 uses the
three flow meshes in the engineering protocol. E01 and X08
are fixed comparisons with no refinement parameter.

The schedules change the benchmark protocol. Start a new baseline for
direct comparisons. Archived reports retain their original grids.

Study inventory
---------------

==================  ========  ====  =========================================
Category            Included  Goal  Scope
==================  ========  ====  =========================================
Analytical                20    20  Heat, DC, transport, mechanics and waves
Experimental               3    20  Ring, tube and partitioned cavity
Material holdouts         18     —  Tabulated optical constants
Imported STEP             10    10  Synthetic multi-part prismatic assemblies
Multiphysics              10    10  One-way transfers and imposed fields
Cross-solver              11    11  Includes SciPy and mesh checks
Engineering               10    10  Device-level verification
Photonics                 10    10  Optical precision studies
==================  ========  ====  =========================================

The default 50 entries exclude CAD, cross-solver, engineering, precision photonics and B01.
Use --library for the original 70 or --all for all 92 checks. Explicitly requesting an unavailable
dependency produces an error. Repeated samples and parameter values never add
to the study count. The companion HTML lists units, assumptions, thresholds,
experimental links and commands. The source of truth is optifem_benchmarks/cases.py.

Partitioned cavity
------------------

B01 and X11 share one experimental geometry. They check the first five
nonzero eigenfrequencies against two independent references from
`Chen and Chen, Table 3 <https://msvlab.ntou.edu.tw/paper/eabe/eabe-01.pdf>`_.
B01 uses the Petyt measurements (5% limit). X11 uses the UT + LM boundary
element calculation (4% limit). Count this as one device experiment.
The model splits the pressure nodes on a rigid baffle except at its tip.
The initial 48-interval result missed B01 at 5.44%. Extending the same
mesh sequence to 96 and 192 intervals gave 5.13% and 4.97%. This is a
marginal result, sensitive to the partition tip. No physical input was
fitted. Run both cases with ``--case B01 --case X11``.

.. list-table:: Measured cavity comparison · B01
   :header-rows: 1

   * - Height intervals
     - First mode (Hz)
     - Maximum relative error
     - 5% target
   * - 12
     - 611.71
     - 7.318%
     - ❌
   * - 24
     - 604.53
     - 6.058%
     - ❌
   * - 48
     - 600.99
     - 5.437%
     - ❌
   * - 96
     - 599.23
     - 5.128%
     - ❌
   * - 192
     - 598.35
     - 4.974%
     - ✅

The lowest mode controls B01. X11 reaches 2.457% at 192 intervals.
Download the `five frequencies at each level <results/partition.json>`_
with the solver environment and one timing sample per level. The JSON
extract omits spatial fields. This development run reports 0.34.0 in
the engine and 0.33.0.dev0 in the installed distribution metadata.
Treat these results as local evidence pending clean wheel replication.

Optical precision
-----------------

Use the development engine with cubic vector modes for ``--photonics``
and ``--all``. P01 retains F05's inclusion geometry and compares the absolute
gap in the real modal indices. It changes both discretizations. The vector
calculation uses quadratic and cubic edge fields on identical curved meshes. The staggered
grid samples permittivity at 12 by 12 points per control area. Check all
five levels because the sampled dielectric boundary moves relative to the
grid. Differences measure agreement between methods and can be nonmonotone.

P02 compares attenuation through two barriers with a complex outgoing slab
pole. P03 checks numerical differentiation of the exact TE10 dispersion
relation. P04 measures the linewidth from interpolated half-depth crossings
of a sampled ring spectrum. The last two isolate spectral postprocessing.
P05–P10 cover anisotropic phase retardation, bend propagation, absorption,
effective area, etalon reflectance and propagation near cutoff. The report
records all grids, tolerances, repeated timings and memory.

Interpretation
--------------

* Relative error is the largest absolute deviation of prediction/reference
  from unity across outputs and repeats. A17 retains the complex phase.
  The final level must meet the specified threshold. Cases marked for a
  decreasing trend must improve at every step. Exact patch checks can already
  reach floating point precision on the first mesh.
* E01 uses a fixed group index calibrated to one device within the same paper.
  Two other devices test spectral spacing only. No spatial refinement applies.
  For E02 require final experimental error at most 1.5% and relative change
  between the last two predictions at most 0.2%. A finer discretization may
  increase disagreement with a measurement as model error becomes visible.
* C01 imports the bundled synthetic STEP fixture via the optional Gmsh backend.
  Each unit cube in mm has a bore parallel to x centered at y = 0.4, z = 0.6 mm.
  The terminals use the x extrema. In 0.29.0 assembly_mesh rejects the meshed
  terminal area at 0.25 mm spacing with its strict area check. C01 does not
  validate named face recovery or arbitrary third-party assemblies.
* X01 compares a scalar LP01 index with a finite outer boundary against the
  analytical fiber solver. This comparison checks the optical prediction.
  It cannot rank solver speed. M02 is a one-way imposed field experiment.

Performance protocol
--------------------

One subprocess per level, three full evaluations by default. Each sample
includes construction, numerical solution, observable extraction and any
reference calculation inside evaluate. The first includes lazy imports.
Interpreter startup and report generation are excluded. Compare raw samples
before interpreting medians. Process peak resident memory includes imports
and all repetitions at that level on Linux and macOS. Other platforms have
null memory. Common BLAS and OpenMP thread settings are requested at one.
The runner records runtime module versions alongside distribution metadata.

Use --effort effort.json with an object such as {"A01": 12.5} to supply timed
human setup minutes. Start with a written specification and stop at the first
runnable model, including troubleshooting and excluding unattended solve time.
Absent measurements remain null. Never estimate human effort from solver time.

Run a second engine with the same suite using --baseline build/current/report.json
and a distinct --output. Different protocol digests are rejected. The report
shows changes in final errors and includes timing and RSS changes when basic
platform and configuration fields match. Verify identical hardware, load and
build flags separately. Performance differences do not fail CI.

Errors, missing results, timeouts and numerical failures give a nonzero exit
status. Per-level errors and warnings remain visible. CI uploads the default
report even for failures. The optional runs require compatible local packages.

Scope and reproducibility
-------------------------

The original 70 entries include **18 material datasets in one interpolation family**.
These do not fill the 17 outstanding experimental device slots. The ten STEP
fixtures are controlled geometric tests, not blind third-party import tests.
The original ten external comparisons include six independent SciPy implementations,
Gmsh cell volumes, MomentRT slab diffusion, PyFiberModes LP01 and PyMieSim
sphere scattering. Separate Linux comparisons are documented in external/README.md. No commercial solver was run. M03–M10 include reduced
one-way couplings and imposed pressure or voltage fields.

The visible spectra in spectra.json come from the CC0 RefractiveIndex.INFO
database (https://github.com/polyanskiy/refractiveindex.info-database,
Polyanskiy 2024, https://doi.org/10.1038/s41597-023-02898-2).
Each case links to its pinned source file with original paper citation and
measurement or modelling conditions. The data include derived optical constants.
Rebuild with python tools/spectra.py. In 400–750 nm select the row nearest
600 nm with four neighbours on each side. Exclude it and interpolate the
complex index from a shrinking bracket. The left and right distances in
rows are (4, 4), (3, 4), (3, 3), (2, 3), (2, 2), (1, 2) and (1, 1).
Each step moves one endpoint while the held-out row stays fixed. Errors are normalized
by the complex modulus. Weak extinction can be poorly constrained even at low
relative error. These are within-table checks, not new optical measurements.

Use python tools/fixtures.py to regenerate C02–C10 with the CAD extra.
The optional Gmsh backend imports each STEP on each level. No executable
external reference data are downloaded at run time.

The library offers searchable per-study plots, numerical tables, individual
JSON and a source archive. A01, A03, A08, A09, A12 and M01 also include cell
centroid fields, pointwise reference values and absolute differences on the
actual mesh. For STEP imports the mesh view is the inlet cross section.
No synthetic field maps are shown for scalar-only results.

CI runs the core on Linux, macOS and Windows. The Linux publication job runs
the full suite on main and checks PyPI every six hours for a newer stable
engine. When releases overlap, the oldest pending stable version runs first. Previous
published summaries are retained for 30 runs. Compare times only for matching
protocols and systems. --history accepts an older report even when the suite
changes, while --baseline enforces the same protocol.
