"""CI05 assembly stress matrix for rigid transforms and binding decisions."""

import json
import math
from OptiFEM import CAD
from pathlib import Path
from tempfile import TemporaryDirectory

# offset in edge lengths, requested bond, expected area fraction or diagnostic
CASES = {
    "full": ((1, 0, 0), True, 1.0),
    "half": ((1, 0.5, 0), True, 0.5),
    "clear": ((1.05, 0, 0), False, 0.0),
    "unintended": ((1, 0, 0), False, "Unexpected"),
    "missing": ((1.05, 0, 0), True, "missing"),
    "edge": ((1, 1, 0), False, "Point or edge"),
    "corner": ((1, 1, 1), False, "Point or edge"),
    "overlap": ((0.9, 0, 0), False, "overlap"),
}


def draw(path, angle, size, case):
    from OptiFEM.cad_verification import fit_imported_cad

    offset, bond, expected = CASES[case]
    with CAD(unit=0.001) as cad:
        a = cad.occ.addBox(0, 0, 0, size, size, size)
        b = cad.occ.addBox(*(size * v for v in offset), size, size, size)
        cad.occ.rotate([(3, a), (3, b)], 0, 0, 0, 0, 0, 1, math.radians(angle))
        cad.occ.translate([(3, a), (3, b)], 7.25, -3.5, 2.1)
        cad.export_step(path=path)
    try:
        fit = fit_imported_cad(
            path=path,
            part_names=["A", "B"],
            contacts=[("A", "B")] if bond else [],
            spacing=0.5e-3 * size,
            max_passes=1,
            volume_rtol=1e-7,
            face_rtol=1e-7,
            max_cells=5000,
        )
    except ValueError as exc:
        return {"error": str(exc), "passed": isinstance(expected, str) and expected in str(exc)}
    area = sum(fit.result.contact_areas.values()) / (size * 1e-3) ** 2
    volume = sum(p.mesh_volume for p in fit.result.parts.values()) / (size * 1e-3) ** 3
    return {
        "area": area,
        "volume": volume,
        "passed": isinstance(expected, float)
        and math.isclose(area, expected, rel_tol=1e-7)
        and math.isclose(volume, 2, rel_tol=1e-7),
    }


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        output = Path("build/contacts.json")
        output.parent.mkdir(exist_ok=True)
        rows = []
        for angle in (0, 17, 45, 83, 137):
            for size in (0.1, 1, 10):
                for case in CASES:
                    result = draw(Path(folder) / "test.step", angle, size, case)
                    rows.append({"angle": angle, "size": size, "case": case, **result})
        output.write_text(json.dumps(rows, allow_nan=False, indent=2) + "\n")
        if not all(row["passed"] for row in rows):
            raise SystemExit(1)
