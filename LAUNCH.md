# Release rehearsal

## Independent beta trial

Provide the candidate wheels, their checksums, supported platform list and
a blank trial record. Give each participant one task without a walkthrough.

1. An optics researcher reproduces P01, changes the wavelength, records both
   indices and their difference, and explains the comparison tolerance.
2. A mechanical engineer imports an unfamiliar assembly they may share,
   assigns two materials and a face load, changes a dimension, remeshes and
   solves. Confirm that the load remained on the intended face or that Studio
   explicitly requested reassignment.
3. A new user opens the transient heater, changes duration, retains one
   reference, closes Studio and reopens the project. Compare the project,
   units and retained result with the original session.

Record the build, platform, browser, input provenance, setup time, first
unexpected step, any help required, final observable with units, expected
range, reproducible failure steps and consent for sharing. Stop the release
for silent reassignment, corrupted projects or stale results. Assign each
failure a regression test and repeat the trial on the corrected build.
Collect anonymized evidence only after consent.

## Five-minute demonstration

| Time | Show | Explain |
|---|---|---|
| 0–1 min | Open a fiber in Studio and inspect the material interfaces | Why the index difference matters |
| 1–2 min | Solve and inspect the two polarization fields | How to identify the physical pair |
| 2–3 min | Open the F05 and P01 benchmark tables side by side | Why close indices can conceal an inaccurate splitting |
| 3–4 min | Inspect the transient grating reference and refinement results | How a known decay rate tests time integration |
| 4–5 min | Reopen a saved project and display the versioned report | Which inputs, references and limitations another researcher needs |

Keep the independent benchmark fixtures clearly identified when switching
from the live Studio model. Prepare an offline copy of the report.

## Archival and publication checklist

- [ ] Freeze reviewed commits and record the engine range Studio supports.
- [ ] Build wheels from tags. Repeat installation, migration and numerical checks.
- [ ] Bundle source, license, checksums, environment lock, JSON, CSV, hardware
  metadata, limitations and the independent reproduction record.
- [ ] Confirm author names, affiliations, identifiers and dataset permissions.
  Review CITATION.cff and .zenodo.json before enabling an archive deposit.
- [ ] Check for an existing Zenodo concept record before creating a version.
  Verify the published DOI resolves to the intended files before citing it.
- [ ] Review the engine paper with the human authors. Verify the journal's
  [submission criteria](https://joss.readthedocs.io/en/latest/submitting.html),
  public history, independent impact and AI disclosure before submitting.
