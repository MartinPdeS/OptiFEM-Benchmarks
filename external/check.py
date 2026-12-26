"""Compare the independently solved observables to matching OptiFEM models."""

import json
import OptiFEM as fem
from optifem_benchmarks.cases import evaluate
from pathlib import Path

references = json.loads(Path("references.json").read_text())
mesh = fem.box_mesh(size=(1, 1, 1), shape=(5, 5, 5))
bar = fem.ElasticSolid(space=mesh, young=1e6, poisson=0, clamp="x_min")
extension = bar.solve(tractions={"x_max": [1e3, 0, 0]}).displacement[:, 0].max()
results = {}
for solver, value, limit in [
    ("FEniCSx", evaluate(code="A03", level=32)[0], 0.002),
    ("Meep64", evaluate(code="A16", level=3)[0], 0.025),
    ("CalculiX", extension, 1e-7),
]:
    reference = references[solver]
    error = float(abs(value / reference - 1))
    results[solver] = {
        "optifem": float(value),
        "reference": reference,
        "error": error,
        "limit": limit,
        "passed": error < limit,
    }
print(json.dumps(results, indent=2))
Path("comparisons.json").write_text(json.dumps(results, allow_nan=False, indent=2))
if not all(row["passed"] for row in results.values()):
    raise SystemExit(1)
