"""Screen cylinder drag against transient incompressible OpenFOAM at Re = 100."""

import json
import numpy as np
import subprocess
from OptiFEM.wake import cylinder_wake
from pathlib import Path

for folder in ("0", "system", "constant"):
    Path(folder).mkdir(exist_ok=True)
a = np.sqrt(0.125)
plane = [(-a, -a), (a, -a), (a, a), (-a, a), (-3, -3), (3, -3), (3, 3), (-3, 3), (9, -3), (9, 3)]
vertices = " ".join(f"({x} {y} {z})" for z in (0, 0.1) for x, y in plane)
blocks = []
arcs = []
for i, (x, y) in enumerate(((0, -0.5), (0.5, 0), (0, 0.5), (-0.5, 0))):
    j = (i + 1) % 4
    for offset in (0, 10):
        arcs.append(f"arc {i + offset} {j + offset} ({x} {y} {offset * 0.01})")
    blocks.append(f"hex ({i} {i + 4} {j + 4} {j} {10 + i} {14 + i} {14 + j} {10 + j}) (24 16 1) simpleGrading (4 1 1)")
blocks.append("hex (5 8 9 6 15 18 19 16) (24 16 1) simpleGrading (1 1 1)")
files = {
    "system/blockMeshDict": f"""convertToMeters 1;
vertices ({vertices});
blocks ({" ".join(blocks)});
edges ({" ".join(arcs)});
boundary (
 inlet {{ type patch; faces ((7 4 14 17)); }}
 outlet {{ type patch; faces ((8 9 19 18)); }}
 cylinder {{ type wall; faces ((1 0 10 11)(2 1 11 12)(3 2 12 13)(0 3 13 10)); }}
 bottom {{ type cyclic; neighbourPatch top; transform translational; separationVector (0 6 0); faces ((4 5 15 14)(5 8 18 15)); }}
 top {{ type cyclic; neighbourPatch bottom; transform translational; separationVector (0 -6 0); faces ((6 7 17 16)(9 6 16 19)); }}
);
mergePatchPairs ();
""",
    "constant/transportProperties": "nu [0 2 -1 0 0 0 0] 0.01;",
    "system/controlDict": """application icoFoam;
startFrom startTime;
startTime 0;
stopAt endTime;
endTime 32;
deltaT 0.01;
writeControl timeStep;
writeInterval 3200;
writeFormat ascii;
functions {
 drag {
  type forceCoeffs;
  libs ("libforces.so");
  patches (cylinder);
  writeControl timeStep;
  writeInterval 10;
  rho rhoInf;
  rhoInf 1;
  CofR (0 0 0);
  liftDir (0 1 0);
  dragDir (1 0 0);
  pitchAxis (0 0 1);
  magUInf 1;
  lRef 1;
  Aref 0.1;
 }
}
""",
    "system/fvSchemes": """ddtSchemes { default Euler; }
gradSchemes { default Gauss linear; }
divSchemes { default none; div(phi,U) Gauss linear; }
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes { default linear; }
snGradSchemes { default corrected; }
""",
    "system/fvSolution": """solvers {
 p { solver PCG; preconditioner DIC; tolerance 1e-7; relTol 0.03; }
 pFinal { $p; relTol 0; }
 U { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-7; relTol 0; }
}
PISO { nCorrectors 2; nNonOrthogonalCorrectors 1; }
""",
}
for field, dimensions, initial, inlet, outlet, wall in [
    ("U", "0 1 -1", "(1 0 0)", "fixedValue; value uniform (1 0 0)", "zeroGradient", "noSlip"),
    ("p", "0 2 -2", "0", "zeroGradient", "fixedValue; value uniform 0", "zeroGradient"),
]:
    files["0/" + field] = f"""dimensions [{dimensions} 0 0 0 0];
internalField uniform {initial};
boundaryField {{
 inlet {{ type {inlet}; }}
 outlet {{ type {outlet}; }}
 cylinder {{ type {wall}; }}
 top {{ type cyclic; }}
 bottom {{ type cyclic; }}
 defaultFaces {{ type empty; }}
}}
"""
for filename, body in files.items():
    field = Path(filename).name
    kind = {"U": "volVectorField", "p": "volScalarField"}.get(field, "dictionary")
    Path(filename).write_text(
        f"FoamFile\n{{ version 2.0; format ascii; class {kind}; object {field}; }}\n" + body + "\n"
    )
# Ubuntu 24.04's OpenFOAM 1912 build fails during function-object initialization.
# Keep the solver and all dictionaries isolated from the host Python environment.
subprocess.run(
    [
        "docker",
        "run",
        "--rm",
        "-v",
        f"{Path.cwd()}:/case",
        "-w",
        "/case",
        "ubuntu:22.04",
        "bash",
        "-ec",
        """apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends openfoam
export WM_PROJECT_DIR=/usr/share/openfoam FOAM_ETC=/usr/share/openfoam/etc
blockMesh > blockMesh.log
checkMesh > checkMesh.log
icoFoam > icoFoam.log
""",
    ],
    check=True,
)
coefficients = next(Path("postProcessing/drag").rglob("*.dat"))
header = next(line for line in coefficients.read_text().splitlines() if line.startswith("#") and "Time" in line)
data = np.loadtxt(coefficients)
drag = data[data[:, 0] >= 19.2, header.split()[1:].index("Cd")].mean()
if not 0 < drag < 10 or data[-1, 0] < 31.9:
    raise ValueError("Incomplete cylinder run")
results = {"OpenFOAM": float(drag), "Re": 100, "window": [19.2, 32], "OptiFEM": {}}
for diameter in (6, 8, 10):
    value = cylinder_wake(reynolds=100, diameter=diameter, speed=1)["drag"]
    results["OptiFEM"][diameter] = {"drag": value, "relative_difference": abs(value / drag - 1)}
print(results)
Path("wake.json").write_text(json.dumps(results, indent=2, allow_nan=False))
