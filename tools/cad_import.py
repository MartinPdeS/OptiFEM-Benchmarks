"""Round-trip industrial features through STEP and BREP and solve DC conduction."""

import argparse
import json
import math
import numpy as np
import OptiFEM as fem
import os
from itertools import combinations
from optifem_benchmarks.meshing import measures, metadata
from pathlib import Path
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from tempfile import TemporaryDirectory
from time import perf_counter

# Area in mm², perimeter in mm, volume component count, boundary Euler characteristic.
CASES = {
    "CI01": (12 - math.pi * 0.55**2, 14 + 2 * math.pi * 0.55, 1, 0),
    "CI02": (math.pi * (1 - 0.9**2), 2 * math.pi * 1.9, 1, 0),
    "CI03": (2.5, 9, 2, 4),
}
LEVELS = ((0.45, 14), (0.30, 24), (0.20, 36))
FORMATS = ("step", "brep")


def shape(cad):
    cad.occ.synchronize()
    solids = cad.model.getEntities(3)
    faces = cad.model.getEntities(2)
    return {
        "solids": len(solids),
        "centroids_mm": sorted(cad.occ.getCenterOfMass(*tag) for tag in solids),
        "faces": len(faces),
        "volume_mm3": sum(cad.occ.getMass(*tag) for tag in solids),
        "area_mm2": sum(cad.occ.getMass(*tag) for tag in faces),
    }


def export(case, folder):
    with fem.CAD(unit=1e-3) as cad:
        occ = cad.occ
        if case == "CI01":
            plate = occ.addBox(0, 0, 0, 4, 3, 1)
            drill = occ.addCylinder(2, 1.5, -0.1, 0, 0, 1.2, 0.55)
            occ.cut([(3, plate)], [(3, drill)])
        elif case == "CI02":
            shell = occ.addCylinder(0, 0, 0, 0, 0, 1, 1)
            core = occ.addCylinder(0, 0, -0.1, 0, 0, 1.2, 0.9)
            occ.cut([(3, shell)], [(3, core)])
        elif case == "CI03":
            occ.addBox(0, 0, 0, 1, 1, 1)
            occ.addBox(1.15, 0, 0, 1.5, 1, 1)
        else:
            raise ValueError(f"Unknown CAD case {case}")
        original = shape(cad)
        cad.gmsh.write(str(folder / f"{case}.brep"))
        cad.export_step(path=folder / f"{case}.step")
        return original


def topology(points, cells):
    """Derive exterior triangles, connected components and shell invariants independently."""
    if len(np.unique(np.sort(cells, axis=1), axis=0)) != len(cells):
        raise ValueError("Duplicate tetrahedron")
    faces = np.sort(cells[:, list(combinations(range(4), 3))].reshape(-1, 3), axis=1)
    faces, counts = np.unique(faces, axis=0, return_counts=True)
    if np.any(counts > 2):
        raise ValueError("Nonmanifold tetrahedral face")
    boundary = faces[counts == 1]
    edges = boundary[:, [[0, 1], [0, 2], [1, 2]]].reshape(-1, 2)
    edges, incidence = np.unique(edges, axis=0, return_counts=True)
    if np.any(incidence != 2):
        raise ValueError("Boundary is not a closed two-manifold along its edges")
    chi = len(np.unique(boundary)) - len(edges) + len(boundary)
    x, y, z = points[boundary].transpose(1, 0, 2)
    area = np.linalg.norm(np.cross(y - x, z - x), axis=1).sum() / 2
    # Link three edges of each cell to its first node to span its vertices.
    i, j = np.repeat(cells[:, 0], 3), cells[:, 1:].ravel()
    graph = coo_matrix((np.ones(len(i)), (i, j)), shape=(len(points), len(points)))
    components = connected_components(graph, directed=False, return_labels=False)
    signed = measures(points, cells)
    return {
        "components": int(components),
        "chi": int(chi),
        "boundary_faces": len(boundary),
        "nonpositive": int(np.count_nonzero(signed <= 0)),
        "mesh_volume_mm3": float(abs(signed).sum() * 1e9),
        "mesh_area_mm2": float(area * 1e6),
    }


def sleeve_volumes(mesh):
    """Integrate the radial flux of (x/2,y/2,0) on each faceted cylindrical wall."""
    vertices = mesh.points[mesh.boundary_facets] * 1000
    sides = vertices[np.ptp(vertices[:, :, 2], axis=1) > 1e-10]
    radii = np.linalg.norm(sides[:, :, :2], axis=2)
    a, b, c = sides.transpose(1, 0, 2)
    normals = np.cross(b - a, c - a)
    flux = np.einsum("ni,ni->n", normals[:, :2], sides.mean(axis=1)[:, :2]) / 4
    result = {}
    for name, radius in [("outer", 1.0), ("inner", 0.9)]:
        selected = np.all(abs(radii - radius) < 1e-8, axis=1)
        result[name + "_mm3"] = float(abs(flux[selected]).sum())
    return result


def evaluate(path, case, spacing, curvature):
    start = perf_counter()
    with fem.CAD(unit=1e-3) as cad:
        if path.suffix == ".step":
            tags = cad.import_step(path=path)
        elif path.suffix == ".brep":
            tags = [tag for dim, tag in cad.occ.importShapes(str(path), highestDimOnly=True) if dim == 3]
        else:
            raise ValueError("Use a STEP or BREP model")
        imported = shape(cad)
        import_s = perf_counter() - start
        start = perf_counter()
        mesh = cad.mesh(regions={"conductor": tags}, spacing=spacing, curvature=curvature)
    mesh_s = perf_counter() - start
    stats = topology(mesh.points, mesh.cells)
    if case == "CI02":
        stats.update(sleeve_volumes(mesh))
        if abs(stats["outer_mm3"] - stats["inner_mm3"] - stats["mesh_volume_mm3"]) > 1e-9:
            raise ValueError("Sleeve flux integral does not match mesh volume")
    if stats["nonpositive"] or stats["boundary_faces"] != len(mesh.boundary_facets):
        raise ValueError("Invalid orientation or boundary incidence")
    area, perimeter, _, _ = CASES[case]
    surface = 2 * area + perimeter
    start = perf_counter()
    dc = fem.CurrentSolver(mesh=mesh, conductivity=1)
    dc.set_voltage(boundary="z_min", voltage=0)
    dc.set_voltage(boundary="z_max", voltage=1)
    solution = dc.solve()
    solve_s = perf_counter() - start
    power = float(solution.dissipated_power)
    return {
        "case": case,
        "format": path.suffix[1:],
        "spacing_mm": spacing,
        "curvature": curvature,
        "import_s": import_s,
        "mesh_s": mesh_s,
        "solve_s": solve_s,
        "cad": imported,
        "cad_volume_error": abs(imported["volume_mm3"] / area - 1),
        "cad_area_error": abs(imported["area_mm2"] / surface - 1),
        "mesh_volume_error": abs(stats["mesh_volume_mm3"] / area - 1),
        "mesh_area_error": abs(stats["mesh_area_mm2"] / surface - 1),
        "nodes": len(mesh.points),
        "cells": len(mesh.cells),
        **stats,
        "power_W": power,
        "reference_W": area * 1e-3,
        "power_error": abs(power / (area * 1e-3) - 1),
        "rms_V": float(np.sqrt(np.mean((solution.values - mesh.points[:, 2] * 1e3) ** 2))),
        "imbalance_A": float(abs(solution.reactions.sum())),
    }


def checks(original, rows):
    expected = [(k, f, h, c) for k in CASES for f in FORMATS for h, c in LEVELS]
    if [(r["case"], r["format"], r["spacing_mm"], r["curvature"]) for r in rows] != expected:
        raise ValueError("Expected complete ordered CAD study")
    result = {}
    for case, (_, _, count, chi) in CASES.items():
        for fmt in FORMATS:
            group = [r for r in rows if r["case"] == case and r["format"] == fmt]
            fine = group[-1]
            result[f"{case}-{fmt}"] = {
                "cad": all(
                    r["cad"]["solids"] == count
                    and r["cad"]["faces"] == original[case]["faces"]
                    and max(r["cad_volume_error"], r["cad_area_error"]) <= 1e-8
                    for r in group
                ),
                "topology": all(r["nonpositive"] == 0 and r["components"] == count and r["chi"] == chi for r in group),
                "balance": all(r["imbalance_A"] <= 1e-9 for r in group),
                "geometry": max(fine["mesh_volume_error"], fine["mesh_area_error"]) <= 0.02,
                "conduction": fine["power_error"] <= 0.02 and fine["rms_V"] <= 0.01,
            }
    return result


def run(output):
    import gmsh

    rows = []
    original = {}
    with TemporaryDirectory() as folder:
        for case in CASES:
            original[case] = export(case, Path(folder))
            for fmt in FORMATS:
                for spacing, curvature in LEVELS:
                    rows.append(evaluate(Path(folder) / f"{case}.{fmt}", case, spacing, curvature))
    report = {
        "protocol": "CI01-CI03",
        "environment": metadata(os.getenv("CXX", "g++")),
        "gmsh": gmsh.__version__,
        "original": original,
        "rows": rows,
        "checks": checks(original, rows),
    }
    output.parent.mkdir(exist_ok=True, parents=True)
    output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(report["checks"])
    if not all(all(g.values()) for g in report["checks"].values()):
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("build/cad-import.json"))
    run(parser.parse_args().output)
