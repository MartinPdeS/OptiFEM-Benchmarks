"""Generate independent references in Debian Bookworm, outside the OptiFEM environment."""

import json
import meep as mp
import numpy as np
import subprocess
import ufl
from dolfinx import fem, mesh
from dolfinx.fem.petsc import LinearProblem
from mpi4py import MPI
from pathlib import Path
from petsc4py import PETSc

# Unit square, T = 0 on both ends, insulated sides, uniform q = 16 and k = 2.
domain = mesh.create_unit_square(MPI.COMM_SELF, 96, 96)
space = fem.FunctionSpace(domain, ("CG", 1))
ends = fem.locate_dofs_geometrical(space, lambda x: np.isclose(x[0], 0) | np.isclose(x[0], 1))
temperature = ufl.TrialFunction(space)
test = ufl.TestFunction(space)
model = LinearProblem(
    2 * ufl.inner(ufl.grad(temperature), ufl.grad(test)) * ufl.dx,
    16 * test * ufl.dx,
    bcs=[fem.dirichletbc(PETSc.ScalarType(0), ends, space)],
    petsc_options={"ksp_type": "preonly", "pc_type": "lu"},
)
rise = fem.assemble_scalar(fem.form(model.solve() * ufl.dx))
results = {"FEniCSx": float(rise)}

# Anti-periodic Bloch cell. Extract the first positive-frequency resonance by Harminv.
for resolution in (32, 64):
    origin = mp.Vector3(z=0.13)
    cell = mp.Simulation(
        cell_size=mp.Vector3(z=1),
        dimensions=1,
        resolution=resolution,
        k_point=mp.Vector3(z=0.5),
        geometry=[
            mp.Block(size=mp.Vector3(mp.inf, mp.inf, 0.5), center=mp.Vector3(z=0.25), material=mp.Medium(epsilon=4))
        ],
        sources=[mp.Source(mp.GaussianSource(0.27, fwidth=0.15), component=mp.Ex, center=origin)],
    )
    modes = mp.Harminv(mp.Ex, origin, 0.27, 0.15)
    cell.run(mp.after_sources(modes), until_after_sources=160)
    results["Meep" + str(resolution)] = min(m.freq for m in modes.modes if m.freq > 0)
    cell.reset_meep()

# One brick passes the exact constant-strain patch with zero Poisson ratio.
Path("bar.inp").write_text("""*HEADING
Axial extension in SI units
*NODE
1,0,0,0
2,1,0,0
3,1,1,0
4,0,1,0
5,0,0,1
6,1,0,1
7,1,1,1
8,0,1,1
*ELEMENT,TYPE=C3D8,ELSET=BAR
1,1,2,3,4,5,6,7,8
*NSET,NSET=FIXED
1,4,5,8
*NSET,NSET=END
2,3,6,7
*MATERIAL,NAME=SOLID
*ELASTIC
1000000.,0.
*SOLID SECTION,ELSET=BAR,MATERIAL=SOLID
*BOUNDARY
FIXED,1,3
*STEP
*STATIC
*CLOAD
END,1,250.
*NODE PRINT,NSET=END
U
*END STEP
""")
subprocess.run(["ccx", "bar"], check=True)
end = [
    float(line.split()[1])
    for line in Path("bar.dat").read_text().splitlines()
    if len(line.split()) == 4 and line.split()[0].isdigit()
]
if len(end) != 4:
    raise ValueError("Missing end nodes")
results["CalculiX"] = float(np.mean(end))
Path("references.json").write_text(json.dumps(results))
