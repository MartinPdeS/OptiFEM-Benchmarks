# CAD qualification and Studio example

Download and open [the interactive dashboard](OptiFEM-qualification.html) locally. It includes the [mechanical holdout](../mechanical-holdout/) and [mesh scaling study](../mesh-scaling/). The frozen policy passed 15 of 21 admitted models.

The [STEP input](STEP-taper.step), [mesh export](STEP-taper.msh), [desktop view](Studio-STEP-strict.png) and [mobile view](Studio-STEP-strict-mobile.png) accompany the Studio example below. Running the capture script replaces those screenshots, the export and the saved study.

## STEP fit, profile sizing and conditional bounds

Studio commit `da5972f` on `codex/cad-meshing-integration` supports optional profile retries, manual profile/trim/rim sizing, global cell intersection checks, and strict one-sided distance bounds. Geometry and heat studies use the same checked meshes. The new **Local sizing and verification** section is in **Blank volume → Assembly → Choose STEP file → Mesh STEP solids**.

Open [the saved taper study](STEP-taper.ofstep) and choose **Generate tetrahedra**. Its 1 nm CAD error allowance is illustrative and must be independently justified in engineering use. Existing v1 studies restore a single sampled fit. New v2 studies require an updated reader to prevent silently dropping strict controls.

| Fit pass | Spacing | Segments/circle | Tetrahedra | Worst area or volume error | Conditional bound |
| --- | ---: | ---: | ---: | ---: | ---: |
| Retry | 800 µm | 8 | 177 | 3.336% | 198.975 µm |
| Accepted | 192 µm | 21 | 3,087 | 0.411% | 151.085 µm |

The geometry tolerance is 2%. The one-sided distance limit is 200 µm on both attempts. The exported mesh has 889 nodes and a minimum mean ratio of 0.3928. The result does not certify CAD-to-mesh coverage or solution accuracy.

[Desktop capture](Studio-STEP-strict.png) · [Mobile capture](Studio-STEP-strict-mobile.png) · [Source STEP](STEP-taper.step) · [Exported Gmsh mesh](STEP-taper.msh)

The [capture script](fit-capture.py) uses a local Studio server on port 8069 and Chromium. Run the following from the Studio repository with the local engine, CAD extra and browser installed. Test selectors intentionally scope pytest to related cases.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
make frontend PYTHON=python
make docs PYTHON=python
PYTEST_ADDOPTS="-k 'step or assembly_export or contact_route' --tb=short" make check PYTHON=python
STUDIO_TEST_PORT=8076 PYTEST_ADDOPTS="-k 'step or interface_study' --tb=short" make browser PYTHON=python
```
