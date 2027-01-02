"""Audit six sibling checkouts, their embedded sources and the complete numerical report.

Run after installing the development packages and generating --all results.
An optional --candidate check requires clean, tagged releases. A passing run
does not establish experimental accuracy or replace platform-specific CI.
"""

import argparse
import hashlib
import importlib.metadata
import json
import math
import numpy as np
import subprocess
import tomllib
from optifem_benchmarks.__main__ import assess, engine_fingerprint
from optifem_benchmarks.cases import CASES
from optifem_benchmarks.report import dependency_drift
from packaging.requirements import Requirement
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("report", type=Path)
parser.add_argument("--candidate", action="store_true")
parser.add_argument("--output", type=Path, default=Path("build/readiness.json"))
args = parser.parse_args()
root = Path(__file__).resolve().parents[2]
engine = root / "OptiFEM"
studio = root / "OptiFEM-Studio"
problems = []
projects = {}
for name in (
    "Scientific-CAD",
    "Scientific-Mesh",
    "Scientific-Renderer",
    "Scientific-Studio",
    "OptiFEM",
    "OptiFEM-Studio",
):
    directory = root / name
    metadata = tomllib.loads((directory / "pyproject.toml").read_text())["project"]
    expected = metadata["version"]
    installed = importlib.metadata.version(name)
    git = ["git", "-C", str(directory)]
    revision = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
    dirty = bool(subprocess.check_output([*git, "status", "--porcelain"]))
    tags = subprocess.check_output([*git, "tag", "--points-at", "HEAD"], text=True).splitlines()
    projects[name] = {"version": expected, "installed": installed, "revision": revision, "dirty": dirty}
    if installed != expected:
        problems.append(f"{name} installed version differs from checkout")
    if args.candidate and (dirty or "v" + expected not in tags):
        problems.append(f"{name} requires a clean version tag for release qualification")
    if name == "OptiFEM-Studio":
        requirements = [Requirement(item) for item in metadata["dependencies"]]
        pins = [item for item in requirements if item.name.lower() == "optifem"]
        if len(pins) != 1 or projects["OptiFEM"]["version"] not in pins[0].specifier:
            problems.append("Studio engine requirement does not match the engine checkout")

geometry = json.loads((engine / "tools/geometry.json").read_text())
frontend = json.loads((studio / "frontend/shared.json").read_text())
for name in ("Scientific-Mesh", "Scientific-CAD", "Scientific-Renderer", "Scientific-Studio"):
    pin = (geometry | frontend)[name]
    if pin["version"] != projects[name]["version"]:
        problems.append(f"{name} pin is out of date")
    files = []
    if name in geometry:
        module = "tetrahedra" if name == "Scientific-Mesh" else "geometry"
        package = name.lower().replace("-", "_")
        files.append((root / name / package / "model.py", engine / "OptiFEM/core" / (module + ".py"), pin["sha256"]))
        if name == "Scientific-Mesh":
            files.extend(
                [
                    (root / name / "cpp/planar.hpp", engine / "cpp/planar.hpp", pin["cpp/planar.hpp"]),
                    (
                        root / name / "scientific_mesh/planar.py",
                        engine / "OptiFEM/core/planar.py",
                        pin["scientific_mesh/planar.py"],
                    ),
                ]
            )
    else:
        for relative, digest in pin["files"].items():
            filename = Path(relative).name
            source = root / name if filename == "LICENSE" else root / name / "frontend/src"
            files.append((source / filename, studio / "frontend" / relative, digest))
    for source, copy, digest in files:
        data = source.read_text(encoding="utf-8")
        if source.name == "planar.py":
            data = data.replace("from . import _native", "from .. import _native")
        if data != copy.read_text(encoding="utf-8") or hashlib.sha256(data.encode()).hexdigest() != digest:
            problems.append(f"{name} source mismatch in {source.name}")

report = json.loads(args.report.read_text())
if report["engine"] != projects["OptiFEM"]["version"]:
    problems.append("Report engine version mismatch")
if report.get("engine_sha256") != engine_fingerprint():
    problems.append("Installed engine files differ from the benchmark run")
if report.get("distribution_versions", {}).get("OptiFEM") != report["engine"]:
    problems.append("Report distribution metadata does not match the imported engine")
drift = dependency_drift(report)
if args.candidate and drift:
    problems.append("Resolve worker dependency version mismatches before candidate qualification")
if report["repeats"] < 3:
    problems.append("Use at least three repeats")
protocol = hashlib.sha256()
suite = root / "OptiFEM-Benchmarks/optifem_benchmarks"
for path in sorted(p for p in suite.iterdir() if p.suffix in (".py", ".step", ".json") and p.name != "report.py"):
    protocol.update(path.read_bytes())
if protocol.hexdigest() != report["protocol"]:
    problems.append("Benchmark protocol has changed since this run")
for code, case in CASES.items():
    record = report["results"].get(code, {})
    rows = record.get("rows", [])
    if record.get("status") != "PASS" or assess(case=case, rows=rows) != "PASS":
        problems.append(f"{code} missing or unsuccessful")
        continue
    for row in rows:
        if row.get("runtime_versions", {}).get("OptiFEM") != report["engine"]:
            problems.append(f"{code} worker engine mismatch at {row['level']}")
        samples = row.get("samples", [])
        if (
            len(samples) != report["repeats"]
            or any(
                not math.isfinite(sample["seconds"]) or sample["seconds"] <= 0 or not math.isfinite(sample["error"])
                for sample in samples
            )
            or row["error"] != max(sample["error"] for sample in samples)
        ):
            problems.append(f"{code} incomplete measurements at {row['level']}")
        for sample in samples:
            predicted = np.asarray(sample["value"]) + 1j * np.asarray(sample["imaginary"])
            reference = np.asarray(sample["reference"]) + 1j * np.asarray(sample["reference_imaginary"])
            if (
                not predicted.size
                or predicted.shape != reference.shape
                or not np.all(np.isfinite(reference))
                or np.any(reference == 0)
                or not np.all(np.isfinite(predicted))
                or not math.isclose(max(abs(predicted / reference - 1)), sample["error"], abs_tol=1e-14)
            ):
                problems.append(f"{code} inconsistent outputs at {row['level']}")
        if not row.get("peak_bytes"):
            problems.append(f"{code} missing peak memory at {row['level']}")
args.output.parent.mkdir(exist_ok=True, parents=True)
args.output.write_text(
    json.dumps(
        {
            "projects": projects,
            "protocol": report["protocol"],
            "required": len(CASES),
            "candidate": args.candidate,
            "dependency_drift": drift,
            "problems": problems,
        },
        indent=2,
    )
    + "\n"
)
print(args.output)
for item in drift:
    print(f"Warning · {item['package']} imported {item['runtime']} but installed metadata reports {item['installed']}")
if problems:
    raise SystemExit("\n".join(problems))
