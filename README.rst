OptiFEM Benchmarks
==================

Run reproducible accuracy and performance studies against a separately installed
OptiFEM engine. The suite uses its public API. The baseline cases adapt work in
OptiFEM v0.29.0 validation/ and tests/ under the MIT license. These are internal
verification studies with explicit references, not independent certification.

Quick start
-----------

Use Python 3.12 or later and an environment with OptiFEM 0.29.0 or newer.

.. code-block:: console

   python -m pip install -e ".[testing]"
   make check
   python -m optifem_benchmarks --output build/current

Open build/current/index.html or process build/current/report.json.
To select studies, repeat --case. Optional dependencies stay outside the engine.

.. code-block:: console

   python -m optifem_benchmarks --case A12 --case E02
   python -m pip install -e ".[cad,comparison]"
   python -m optifem_benchmarks --all --output build/full

Study inventory
---------------

==================  ========  ====  =========================================
Category            Included  Goal  Scope
==================  ========  ====  =========================================
Analytical                20    20  Heat, DC, transport, mechanics and waves
Experimental               2    20  Microring spacing and tube resonance
Imported STEP              1    10  Synthetic two-part bored conductor
Multiphysics               2    10  Joule heating and prescribed piezo strain
Cross-solver               1    10  LP01 mode against PyFiberModes
==================  ========  ====  =========================================

The default 24 studies exclude C01 and X01. Explicitly requesting an unavailable
dependency produces an error. Repeated samples and parameter values never add
to the study count. The companion HTML lists units, assumptions, thresholds,
experimental links and commands. The source of truth is optifem_benchmarks/cases.py.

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
