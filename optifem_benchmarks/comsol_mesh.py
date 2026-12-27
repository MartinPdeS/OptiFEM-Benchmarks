"""Compare a single COMSOL MPHTXT mesh with a generated unit square or cube."""

import argparse
import hashlib
import json
import math
import numpy as np
import OptiFEM as fem
import sys
from .meshing import audit, metadata
from pathlib import Path


def read_mphtxt(data, scale):
    """Parse one Mesh v4 object, preserving element winding and domain identifiers."""
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError("Provide a finite positive scale in metres per coordinate unit")
    rows = (line.partition("#")[0].split() for line in data.decode("utf-8-sig").splitlines())
    rows = (row for row in rows if row)

    def record(width, description):
        row = next(rows, None)
        if row is None or len(row) != width:
            raise ValueError(f"Expected {width} fields for {description}, got {row}")
        return row

    def integer(name):
        return int(record(1, name)[0])

    def name():
        count, text = record(2, "length-prefixed name")
        if int(count) != len(text):
            raise ValueError(f"Invalid string length for {text}")
        return text

    if record(2, "format") != ["0", "1"] or integer("tag count") != 1:
        raise ValueError("Expected a single MPHTXT 0 1 mesh")
    name()
    if integer("type count") != 1 or name() != "obj" or record(3, "object") != ["0", "0", "1"]:
        raise ValueError("Expected a single mesh object")
    if name() != "Mesh" or integer("version") != 4:
        raise ValueError("Only MPHTXT Mesh version 4 is supported")
    dim = integer("space dimension")
    count = integer("vertex count")
    base = integer("lowest vertex index")
    if dim not in (2, 3) or count < dim + 1 or base < 0:
        raise ValueError("Invalid dimension, point count or vertex base")
    points = np.array([record(dim, "vertex") for _ in range(count)], dtype=float) * scale
    if not np.isfinite(points).all():
        raise ValueError("Nonfinite mesh coordinates")
    blocks = {}
    kind = "tri" if dim == 2 else "tet"
    for _ in range(integer("element type count")):
        tag = name()
        width = integer("vertices per element")
        size = integer("element count")
        if (
            tag in blocks
            or tag not in ("vtx", "edg", "tri", "tet")
            or width != {"vtx": 1, "edg": 2, "tri": 3, "tet": 4}[tag]
            or width > dim + 1
            or size < 0
        ):
            raise ValueError(f"Unsupported or repeated block {tag}. Export linear simplices only.")
        indices = np.array([record(width, tag) for _ in range(size)], dtype=np.int64)
        if size and (indices.min() < base or indices.max() >= base + count):
            raise ValueError(f"Out-of-range vertex in {tag}")
        entities = integer("geometric entity count")
        if entities not in (0, size):
            raise ValueError(f"Inconsistent geometric entity count for {tag}")
        labels = [integer("geometric entity index") for _ in range(entities)]
        blocks[tag] = (indices - base, labels)
    if next(rows, None) is not None:
        raise ValueError("Unexpected trailing data after mesh")
    if kind not in blocks or not len(blocks[kind][0]):
        raise ValueError(f"Missing domain elements ({kind})")
    cells, labels = blocks[kind]
    return points, cells, labels


def measure(points, cells):
    """Use the same strict geometry checks and linear Galerkin solve for both meshes."""
    try:
        from OptiFEM.mesh_checks import validate_mesh
    except ImportError as error:
        raise RuntimeError("Install the OptiFEM checkout with strict mesh_checks support.") from error

    if points.min() < 0 or points.max() > 1:
        raise ValueError("Expected the unit square or cube at the origin. Check coordinate scale.")
    validate_mesh(points=points, cells=cells, require_positive=True, expected_measure=1)
    result = audit(points, cells, None)
    if result["interior_free"] or result["invalid"]:
        raise ValueError("Expected positive cells and all exterior facets on unit domain walls")
    space = fem.FunctionSpace(points=points, cells=cells)
    exact = np.cos(math.pi * points[:, 0])
    mass = space.mass()
    field = (space.stiffness() + mass).solve(rhs=mass @ ((math.pi**2 + 1) * exact))
    result["rms_K"] = float(np.sqrt(np.mean((field - exact) ** 2)))
    result["relative_rms"] = float(np.linalg.norm(field - exact) / np.linalg.norm(exact))
    result["boundary_measure_error"] = float(abs(space.boundary_measures.sum() - 2 * points.shape[1]))
    # Common physical norm. Integrate the squared P1 error against cos(pi*x)
    # by tensor Gauss quadrature under a collapsed unit-cube mapping.
    dim = points.shape[1]
    nodes, weights = np.polynomial.legendre.leggauss(6)
    coords = np.array(np.meshgrid(*([(nodes + 1) / 2] * dim))).reshape(dim, -1)
    weights = np.prod(np.meshgrid(*([weights / 2] * dim)), axis=0).ravel()
    remaining = np.ones_like(weights)
    bary = []
    for coord in coords:
        weights *= remaining
        bary.append(remaining * coord)
        remaining *= 1 - coord
    basis = np.vstack([*bary, remaining])
    integral = 0.0
    for start in range(0, len(cells), 1024):
        subset = cells[start : start + 1024]
        error = field[subset] @ basis - np.cos(math.pi * (points[subset, 0] @ basis))
        integral += float(space.measures[start : start + 1024] @ ((error**2) @ weights))
    result["relative_l2"] = math.sqrt(2 * math.factorial(dim) * integral)
    return result


def compare(reference, *, dim, n, scale=1.0, version=None):
    """The two sides differ only in mesh data. A missing export never counts as a pass."""
    if dim not in (2, 3) or n < 1:
        raise ValueError("Expected dimension 2 or 3 and positive subdivision count")
    report = {"protocol": "unit-simplex-v1", "environment": metadata(None), "dimension": dim, "subdivisions": n}
    if reference is None or not reference.exists():
        return {**report, "status": "inconclusive", "reason": "No MPHTXT reference supplied or file missing"}
    data = reference.read_bytes()
    points, cells, labels = read_mphtxt(data, scale)
    if points.shape[1] != dim:
        raise ValueError("Reference dimension differs from requested domain")
    report["reference"] = {
        "sha256": hashlib.sha256(data).hexdigest(),
        "metres_per_unit": scale,
        "declared_comsol_version": version,
        "domain_ids": sorted(set(labels)),
        **measure(points, cells),
    }
    mesh = (
        fem.rectangle_mesh(size=(1, 1), shape=(n, n)) if dim == 2 else fem.box_mesh(size=(1, 1, 1), shape=(n + 1,) * 3)
    )
    report["optifem"] = measure(mesh.points, mesh.cells)
    report["optifem_minus_reference"] = {
        key: report["optifem"][key] - report["reference"][key]
        for key in ("nodes", "elements", "relative_l2", "relative_rms", "measure_error", "boundary_measure_error")
    }
    report["solver_for_both_meshes"] = "OptiFEM P1 screened diffusion"
    report["status"] = "measured"
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--dimension", type=int, choices=[2, 3], required=True)
    parser.add_argument("--subdivisions", type=int, required=True)
    parser.add_argument("--metres-per-unit", type=float, default=1.0)
    parser.add_argument("--comsol-version")
    args = parser.parse_args()
    try:
        report = compare(
            args.reference,
            dim=args.dimension,
            n=args.subdivisions,
            scale=args.metres_per_unit,
            version=args.comsol_version,
        )
        print(json.dumps(report, indent=2, allow_nan=False))
    except (ValueError, RuntimeError, OSError, OverflowError) as error:
        parser.error(str(error))
    if report["status"] == "inconclusive":
        sys.exit(2)
