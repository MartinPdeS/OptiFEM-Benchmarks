"""Select visible-band optical constants from a pinned CC0 database snapshot."""

import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REVISION = "e6d15e364f70de1cad8a96a20f75689f2fba8b21"
MATERIALS = "Au/Johnson Ag/Johnson Cu/Johnson Fe/Johnson Ni/Johnson Ti/Johnson Cr/Johnson Co/Johnson Pd/Johnson Al/McPeak Si/Aspnes Ge/Aspnes GaAs/Aspnes InP/Aspnes H2O/Hale ZnO/Querry SiC/Larruquert TiO2/Siefke".split()


def read_spectrum(key):
    """Read the author's tabulated wavelength in µm and complex index columns."""
    url = f"https://raw.githubusercontent.com/polyanskiy/refractiveindex.info-database/{REVISION}/database/data/main/{key.replace('/', '/nk/')}.yml"
    raw = subprocess.check_output(["curl", "-fsSL", "--retry", "2", url], text=True)
    data = []
    for line in raw.split("data: |")[-1].strip().splitlines():
        if not line.strip():
            continue
        if len(line.split()) != 3:
            continue
        row = list(map(float, line.split()))
        if 0.4 <= row[0] <= 0.75:
            data.append(row)
    if len(data) < 9 or "tabulated nk" not in raw:
        raise ValueError(key)
    return {"material": key, "source": url, "rows": data}


with ThreadPoolExecutor(4) as pool:
    records = list(pool.map(read_spectrum, MATERIALS))
(Path(__file__).resolve().parents[1] / "optifem_benchmarks" / "spectra.json").write_text(
    json.dumps(records, indent=2) + "\n"
)
