"""Audit IC02 fit recoveries against the corresponding trimmed FreeCAD faces."""

import argparse
import hashlib
import json
import math
from pathlib import Path
from tools.kicad_corpus import read_rows


def recoveries(original, revised):
    if [r["sha256"] for r in original] != [r["sha256"] for r in revised[: len(original)]]:
        raise ValueError("Unpaired inputs")
    return [
        b for a, b in zip(original, revised) if a["mesh"]["stage"] == "fit_rejected" and b["mesh"]["stage"] == "passed"
    ]


def source(root, row):
    path = (root / row["path"]).resolve()
    if not path.is_relative_to(root.resolve()) or hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
        raise ValueError("Unrecognized CAD file")
    return path


def extract(root, row):
    import numpy as np
    from OptiFEM.cad_import import checked_import
    from OptiFEM.cad_verification import checked_cad_mesh

    h = row["mesh"]["spacing_m"]
    with checked_import(path=source(root, row)) as model:
        cad = model.cad
        (tag,) = model.tags
        result = checked_cad_mesh(
            cad=cad,
            regions={"part-0": [tag]},
            spacing=h * 1000,
            volume_rtol=0.01,
            face_rtol=0.02,
            max_deviation=h / 4,
            curvature=24,
            trim_intervals=4,
            max_cells=500000,
        )
        dev = result.parts["part-0"].sampled_deviation
        if len(result.space.cells) != row["mesh"]["cells"] or not math.isclose(
            dev, row["mesh"]["deviation_m"], rel_tol=1e-8
        ):
            raise ValueError("Unexpected mesh on replay")
        nodes, xyz, _ = cad.model.mesh.getNodes()
        coords = dict(zip(map(int, nodes), np.asarray(xyz).reshape(-1, 3)))
        samples = []
        for _, face in cad.model.getBoundary([(3, tag)], oriented=False):
            tris = cad.model.mesh.getElementsByType(2, face)[1].reshape(-1, 3).tolist()
            edges = {tuple(sorted((t[i], t[(i + 1) % 3]))) for t in tris for i in range(3)}
            points = [np.mean([coords[n] for n in ids], axis=0).tolist() for ids in tris + sorted(edges)]
            samples.append(
                {"area": cad.occ.getMass(2, face), "center": cad.occ.getCenterOfMass(2, face), "points": points}
            )
    return {"path": row["path"], "sha256": row["sha256"], "support_m": dev, "limit_m": h / 4, "samples": samples}


def trimmed(root, row):
    import FreeCAD
    import Part

    faces = list(Part.read(str(source(root, row))).Faces)
    maximum = 0
    count = 0
    for sample in row["samples"]:
        matches = [
            i
            for i, f in enumerate(faces)
            if math.isclose(f.Area, sample["area"], rel_tol=1e-8) and math.dist(f.CenterOfMass, sample["center"]) < 1e-8
        ]
        if len(matches) != 1:
            raise ValueError("Ambiguous trimmed face")
        face = faces.pop(matches[0])
        for xyz in sample["points"]:
            distance = Part.Vertex(FreeCAD.Vector(*xyz)).distToShape(face)[0] * 1e-3
            if not math.isfinite(distance):
                raise ValueError("Invalid distance")
            maximum = max(maximum, distance)
            count += 1
    if faces or not count:
        raise ValueError("Incomplete face sample")
    return {k: v for k, v in row.items() if k != "samples"} | {
        "trimmed_m": maximum,
        "points": count,
        "faces": len(row["samples"]),
        "passed": maximum <= row["limit_m"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("extract", "trimmed"))
    parser.add_argument("root", type=Path)
    parser.add_argument("temporary", type=Path)
    parser.add_argument("--results", type=Path, default=Path("results/kicad-step"))
    args = parser.parse_args()
    if args.mode == "extract":
        pairs = recoveries(read_rows(args.results / "meshes.jsonl"), read_rows(args.results / "analytic.jsonl"))
        with args.temporary.open("x") as stream:
            for row in pairs:
                print(json.dumps(extract(args.root, row), allow_nan=False), file=stream)
    else:
        results = [trimmed(args.root, row) for row in read_rows(args.temporary)]
        with (args.results / "trimmed.json").open("x") as stream:
            json.dump(results, stream, indent=2, allow_nan=False)
            stream.write("\n")


if __name__ == "__main__":
    main()
