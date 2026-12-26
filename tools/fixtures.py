"""Generate millimetre-scale assembly fixtures with known prismatic cross sections."""

import OptiFEM as fem
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "optifem_benchmarks"
for code in range(2, 11):
    with fem.CAD(unit=1e-3) as cad:
        occ = cad.occ
        for x in range(3 if code == 10 else 2):
            if code in (2, 3):
                solid = occ.addCylinder(x, 0.5, 0.5, 1, 0, 0, 0.45)
            else:
                solid = occ.addBox(x, 0, 0, 1, 1, 1)
            tools = []
            if code == 3:
                tools = [occ.addCylinder(x - 0.1, 0.5, 0.5, 1.2, 0, 0, 0.25)]
            if code == 4:
                tools = [occ.addBox(x - 0.1, 0.5, 0.5, 1.2, 0.6, 0.6)]
            if code == 5:
                tools = [occ.addBox(x - 0.1, 0.25, 0.25, 1.2, 0.5, 0.5)]
            if code == 6:
                tools = [occ.addBox(x - 0.1, 0.25, 0.25, 1.2, 0.5, 0.85)]
            if code == 7:
                tools = [occ.addCylinder(x - 0.1, y, z, 1.2, 0, 0, 0.12) for y in (0.25, 0.75) for z in (0.25, 0.75)]
            if code == 8:
                tools = [occ.addBox(x - 0.1, y, 0.2, 1.2, 0.125, 0.9) for y in (0.125, 0.375, 0.625)]
            if code == 9:
                tools = [occ.addBox(x - 0.1, y, 0.25, 1.2, 0.375, 0.5) for y in (0, 0.625)]
            if tools:
                occ.cut([(3, solid)], [(3, tool) for tool in tools])
        cad.export_step(path=root / f"C{code:02d}.step")
