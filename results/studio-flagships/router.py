"""Replay with OptiFEM 0.34.0 and Studio 0.28.0 development sources."""
import json
from pathlib import Path
from optifem_studio.flagships import run_flagship, export_study

# Accepted step budget. The mesh target is in percentage points.
project = json.loads('{"study": "router"}')
result = run_flagship(project=project)
print(result["metrics"])
for check in result["checks"]:
    print("PASS" if check["passed"] else "FAIL", check["label"], check["error"], check["unit"])
files = export_study(report=result)
Path("router.html").write_text(files["html"],encoding="utf-8")
