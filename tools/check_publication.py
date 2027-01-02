"""Check that both public reports represent a complete run of one release."""

import argparse
import json
from optifem_benchmarks.cases import CASES
from pathlib import Path


def check_publication(directory, version):
    reports = []
    for path, groups in ((directory, "AEMXC"), (directory / "engineering", "F")):
        report = json.loads((path / "report.json").read_text())
        required = {code for code in CASES if code[0] in groups and code != "X11"}
        if set(report["results"]) != required:
            raise ValueError(f"{path} has incomplete or unexpected study IDs")
        if report["engine"] != version or report["distribution_versions"]["OptiFEM"] != version:
            raise ValueError(f"{path} engine version mismatch")
        for code, record in report["results"].items():
            if tuple(row["level"] for row in record["rows"]) != CASES[code].levels:
                raise ValueError(f"Incomplete refinement schedule for {code}")
            for row in record["rows"]:
                if "failure" in row:
                    continue
                if len(row["samples"]) != report["repeats"]:
                    raise ValueError(f"Incomplete repetitions for {code}")
                if row["runtime_versions"]["OptiFEM"] != version:
                    raise ValueError(f"Worker engine mismatch for {code}")
        reports.append(report)
    for key in (
        "engine_sha256",
        "protocol",
        "python",
        "numpy",
        "platform",
        "threads",
        "repeats",
        "distribution_versions",
    ):
        if not reports[0][key] or reports[0][key] != reports[1][key]:
            raise ValueError(f"Reports disagree on {key}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("version")
    args = parser.parse_args()
    check_publication(args.directory, args.version)
