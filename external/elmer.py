"""Generate a linear triangular Elmer model and integrate the coupled thermal result."""

import json
import numpy as np
import subprocess
from optifem_benchmarks.cases import evaluate
from pathlib import Path

directory = Path("mesh")
directory.mkdir(exist_ok=True)
records = []
for n in (8, 16, 32):
    nodes = [f"{j * (n + 1) + i + 1} -1 {i / n} {j / n} 0" for j in range(n + 1) for i in range(n + 1)]
    triangles = []
    boundary = []
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i + 1
            b = a + n + 1
            triangles.extend([(a, a + 1, b + 1), (a, b + 1, b)])
            if i == 0:
                boundary.append(f"{len(boundary) + 1} 1 {len(triangles)} 0 202 {b} {a}")
            if i == n - 1:
                boundary.append(f"{len(boundary) + 1} 2 {len(triangles) - 1} 0 202 {a + 1} {b + 1}")
    (directory / "mesh.header").write_text(
        f"{len(nodes)} {len(triangles)} {len(boundary)}\n2\n303 {len(triangles)}\n202 {len(boundary)}\n"
    )
    (directory / "mesh.nodes").write_text("\n".join(nodes) + "\n")
    (directory / "mesh.elements").write_text(
        "".join(f"{i} 1 303 {a} {b} {c}\n" for i, (a, b, c) in enumerate(triangles, 1))
    )
    (directory / "mesh.boundary").write_text("\n".join(boundary) + "\n")
    Path("heater.sif").write_text("""Header
  Mesh DB "." "mesh"
End
Simulation
  Coordinate System = Cartesian 2D
  Simulation Type = Steady State
  Steady State Max Iterations = 2
End
Body 1
  Equation = 1
  Material = 1
  Body Force = 1
End
Equation 1
  Active Solvers(3) = 1 2 3
End
Material 1
  Electric Conductivity = 4
  Heat Conductivity = 2
  Density = 1
  Heat Capacity = 1
End
Body Force 1
  Joule Heat = Logical True
End
Solver 1
  Equation = Static Current
  Variable = Potential
  Procedure = "StatCurrentSolve" "StatCurrentSolver"
  Calculate Joule Heating = True
  Linear System Solver = Direct
  Linear System Direct Method = UMFPACK
End
Solver 2
  Equation = Heat Equation
  Variable = Temperature
  Procedure = "HeatSolve" "HeatSolver"
  Linear System Solver = Direct
  Linear System Direct Method = UMFPACK
End
Solver 3
  Exec Solver = After Simulation
  Equation = SaveScalars
  Procedure = "SaveData" "SaveScalars"
  Filename = "mean.dat"
  Variable 1 = Temperature
  Operator 1 = int mean
End
Boundary Condition 1
  Target Boundaries(1) = 1
  Potential = 1
  Temperature = 300
End
Boundary Condition 2
  Target Boundaries(1) = 2
  Potential = 0
  Temperature = 300
End
""")
    subprocess.run(["ElmerSolver", "heater.sif"], check=True)
    file = next(Path(".").rglob("mean.dat"))
    labels = file.with_suffix(".dat.names").read_text().lower().splitlines()
    (column,) = [int(line.split(":")[0]) - 1 for line in labels if "temperature" in line]
    rise = float(np.loadtxt(file, ndmin=2)[-1, column]) - 300
    value = float(evaluate(code="M01", level=n)[0])
    records.append({"intervals": n, "Elmer_K": rise, "OptiFEM_K": value, "relative_error": abs(value / rise - 1)})
    print(records[-1])
Path("elmer.json").write_text(json.dumps(records, indent=2, allow_nan=False))
if any(r["relative_error"] > 1e-5 for r in records):
    raise SystemExit("Check Joule source transfer")
