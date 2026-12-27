"""Instrument a disposable copy of Sample::mesh without changing the engine API."""

import csv
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

MARKERS = (
    "    // The enclosing ball catches small objects",
    "    // Snap near-surface nodes before cutting.",
    "    // Give each slab a temporary material identity.",
    "    auto [x, c] = work.arrays();",
)
CLOCK = """
#include <chrono>
#include <iostream>
using Clock = std::chrono::steady_clock;
static Clock::time_point stamp[6];
"""
DRIVER = """
int main() {
    optifem::Sample model({1,1,1});
    model.add_sphere("insert", {0.46,0.53,0.52}, 0.24);
    for (int n : {4,6,8,12}) {
        for (int k = 0; k < 6; ++k) {
            double h = 1.0 / n;
            stamp[0] = Clock::now();
            auto space = model.mesh({h,h,h}, 1, 0);
            stamp[5] = Clock::now();
            if (k == 0) continue;
            std::cout << n << "," << k << "," << space.cells().rows();
            for (int j = 1; j <= 5; ++j)
                std::cout << "," << std::chrono::duration_cast<std::chrono::nanoseconds>(
                    stamp[j] - stamp[j-1]).count();
            std::cout << std::endl;
        }
    }
}
"""


def profile(engine):
    source = engine / "cpp"
    revision = subprocess.check_output(["git", "-C", str(engine), "rev-parse", "HEAD"], text=True).strip()
    subprocess.run(
        ["git", "-C", str(engine), "diff", "--exit-code", "HEAD", "--", "cpp", "third_party"],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    code = (source / "sample.cpp").read_text(encoding="utf-8")
    for number, marker in enumerate(MARKERS, 1):
        if code.count(marker) != 1:
            raise ValueError(f"Unknown code layout at marker {number}. Review timing boundaries.")
        code = code.replace(marker, f"    stamp[{number}] = Clock::now();\n" + marker)
    with TemporaryDirectory() as tmp:
        path = Path(tmp)
        with ZipFile(engine / "third_party" / "eigen-3.4.0.zip") as eigen:
            eigen.extractall(path)
        cpp = path / "profile.cpp"
        cpp.write_text(CLOCK + code + DRIVER, encoding="utf-8")
        binary = path / "measure"
        units = [source / f"{name}.cpp" for name in ("assembly", "mesh", "geometry", "adapt", "optimize")]
        subprocess.run(
            [
                "g++",
                "-std=c++17",
                "-O3",
                "-DNDEBUG",
                "-DEIGEN_MPL2_ONLY=1",
                "-pthread",
                "-I",
                str(source),
                "-I",
                tmp,
                str(cpp),
                *map(str, units),
                "-o",
                str(binary),
            ],
            check=True,
        )
        for line in subprocess.check_output([str(binary)], text=True).splitlines():
            yield [revision, *map(int, line.split(","))]


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        [
            "revision",
            "n",
            "draw",
            "elements",
            "grid_ns",
            "local_refine_ns",
            "fit_label_ns",
            "partition_ns",
            "export_assembly_ns",
        ]
    )
    for directory in sys.argv[1:]:
        writer.writerows(profile(Path(directory).resolve()))
        sys.stdout.flush()
