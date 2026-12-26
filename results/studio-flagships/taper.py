"""Replay with OptiFEM 0.34.0 and Studio 0.28.0 development sources."""
import json
from pathlib import Path
from optifem_studio.flagships import run_flagship, export_study

# Exit radius · µm. The mesh target is in percent.
project = json.loads('{"study": "taper"}')
result = run_flagship(project=project)
print(result["metrics"])
for check in result["checks"]:
    print("PASS" if check["passed"] else "FAIL", check["label"], check["error"], check["unit"])
files = export_study(report=result)
Path("taper.html").write_text(files["html"],encoding="utf-8")
