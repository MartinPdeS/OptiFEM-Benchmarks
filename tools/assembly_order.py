"""Partial circular contact, bonded foil and paired linear/quadratic scalar studies."""

import json
import numpy as np
from pathlib import Path
from tempfile import TemporaryDirectory


def assembly(folder):
    from OptiFEM import CAD, CurrentSolver
    from OptiFEM.cad_import import checked_import
    from OptiFEM.cad_selections import capture_selections
    from OptiFEM.cad_verification import fit_imported_cad

    p = folder / "foil.step"
    for reverse in (True, False):
        with CAD(unit=0.001) as cad:
            layers = [(0, 0.001), (0.001, 0.2)]
            for z, h in layers[::-1] if reverse else layers:
                cad.occ.addBox(0, 0, z, 1, 1, h)
            cad.export_step(path=p)
        if reverse:
            with checked_import(path=p) as c:
                upper, lower = c.tags
                selected = capture_selections(
                    imported=c,
                    parts={"foil": lower, "pad": upper},
                    faces={
                        "hot": ("foil", c.cad.face(solid=lower, direction="-z")),
                        "cold": ("pad", c.cad.face(solid=upper, direction="+z")),
                    },
                )
                (folder / "foil.json").write_text(json.dumps(selected, allow_nan=False))
    foil = []
    for target in (0, 0.015):
        fit = fit_imported_cad(
            path=p,
            selections=json.loads((folder / "foil.json").read_text()),
            contacts=[("foil", "pad")],
            spacing=0.001,
            curvature=16,
            minimum_ratio=target,
            repair_quality=bool(target),
            max_passes=4,
        )
        a = fit.result
        dc = CurrentSolver(mesh=a.space, conductivity={"foil": 1.0, "pad": 2.0})
        for terminal, value in (("hot", 1.0), ("cold", 0.0)):
            dc.set_voltage(boundary=fit.boundaries[terminal], voltage=value)
        field = dc.solve()
        z = a.space.points[:, 2]
        reference = 1 - (np.minimum(z, 1e-6) + np.maximum(z - 1e-6, 0) / 2) / 101e-6
        foil.append(
            {
                "cells": len(a.space.cells),
                "area_m2": a.contact_areas[("foil", "pad")],
                "passes": len(fit.history),
                "minimum": a.minimum_ratio,
                "power_W": float(field.dissipated_power),
                "error_V": float(abs(reference - field.potential).max()),
            }
        )
    p = folder / "post.step"
    with CAD(unit=0.001) as c:
        c.occ.addBox(-1, -1, 0, 2, 2, 0.5)
        c.occ.addCylinder(0, 0, 0.5, 0, 0, 1, 0.4)
        c.export_step(path=p)
    post = []
    for trim in (None, 5, 10):
        a = fit_imported_cad(
            path=p,
            part_names=["base", "post"],
            contacts=[("post", "base")],
            spacing=0.001,
            curvature=16,
            trim_intervals=trim,
            volume_rtol=0.08,
            face_rtol=0.08,
            max_passes=1,
        ).result
        area = a.contact_areas[("base", "post")]
        post.append(
            {
                "trim": trim,
                "area_m2": area,
                "area_error": abs(area / (np.pi * 0.0004**2) - 1),
                "cells": len(a.space.cells),
                "minimum": a.minimum_ratio,
            }
        )
    return {"foil": foil, "post": post}


def order():
    from OptiFEM.hybrid import mapped_mesh, solve_diffusion
    from OptiFEM.hybrid_quadratic import solve_quadratic

    rows = []
    for n in (4, 8, 12):
        line = np.linspace(0, 1, n + 1)
        ring = mapped_mesh(x=line + 1, y=None, sectors=4 * n)
        cube = mapped_mesh(x=line, y=line, z=line, transition=n // 2)
        for degree, solve in enumerate([solve_diffusion, solve_quadratic], start=1):
            flux = solve(mesh=ring, rtol=1e-12)
            current = flux.residual[ring.end if degree == 1 else flux.end].sum()
            t = solve(mesh=cube, source=2, end=0, rtol=1e-12)
            nodes = cube if degree == 1 else t
            z = nodes.points[:, 2]
            rows.append(
                {
                    "n": n,
                    "order": degree,
                    "temperature_dofs": len(t.values),
                    "conductance_dofs": len(flux.values),
                    "error_K": float(abs(t.values - z * (1 - z)).max()),
                    "out_W": [float(-t.residual[ids].sum()) for ids in [nodes.start, nodes.end]],
                    "conductance_error": float(abs(current * np.log(2) / (2 * np.pi) - 1)),
                }
            )
    return rows


if __name__ == "__main__":
    with TemporaryDirectory() as work:
        result = assembly(Path(work))
    result["order"] = order()
    Path("results/assembly-order/draws.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
