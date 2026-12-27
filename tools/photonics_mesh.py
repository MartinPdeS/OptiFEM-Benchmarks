"""Small analytical qualification problems for optical discretizations."""

import argparse
import json
import math
import numpy as np
import OptiFEM as fem
import os
import scipy
from optifem_benchmarks.meshing import measures, metadata
from pathlib import Path
from scipy import sparse
from scipy.linalg import eigvals
from scipy.optimize import brentq
from scipy.sparse.linalg import eigsh
from scipy.special import j0, j1, k0, k1, y0
from time import perf_counter

WAVE = 1.55e-6
K = 2 * math.pi / WAVE
LIMITS = {"PM01": [1e-4], "PM02": [0.01], "PM03": [0.005], "PM04": [0.002], "PM05": [0.002, 0.05], "PM06": [0.01]}


def fiber(n):
    radius = 4.1e-6
    clad = 1.444
    core = math.hypot(clad, 0.14)
    v = K * radius * 0.14

    def characteristic(u):
        w = math.sqrt(v * v - u * u)
        return u * j1(u) / j0(u) - w * k1(w) / k0(w)

    u = brentq(characteristic, 0, v - 1e-10)
    reference = math.sqrt(core**2 - (u / (K * radius)) ** 2)
    mesh = fem.fiber_mesh(core_radius=radius, outer_radius=8 * radius, resolution=4 * n)
    inside = np.linalg.norm(mesh.points, axis=1)[mesh.cells].max(axis=1) <= radius * (1 + 1e-12)
    indices, _ = fem.solve_modes(space=mesh, wavelength=WAVE, refractive_index=np.where(inside, core, clad))
    return mesh, [indices[0]], [reference], 0


def strip(x):
    """Tie both rows to a single transverse field value per column."""
    # The tied strip height cancels in the pencil. Scale it with the
    # smallest interval to avoid deliberately ill-conditioned triangles.
    width = x[-1] - x[0]
    base = fem.rectangle_mesh(size=(width, min(np.diff(x))), shape=(len(x) - 1, 1))
    column = np.rint(base.points[:, 0] / width * (len(x) - 1)).astype(int)
    points = base.points.copy()
    points[:, 0] = x[column]
    mesh = fem.FunctionSpace(points=points, cells=base.cells)
    tie = sparse.csr_matrix((np.ones(len(column)), (np.arange(len(column)), column)), shape=(len(column), len(x)))
    return mesh, tie


def coupler(n):
    clad, core = 1.45, 2.0
    gap, width, pad = 0.3e-6, 0.4e-6, 2e-6

    def mode(odd):
        def residual(index):
            gamma = K * math.sqrt(index**2 - clad**2)
            q = K * math.sqrt(core**2 - index**2)
            tangent = math.tanh(gamma * gap / 2)
            derivative = gamma * (1 / tangent if odd else tangent)
            c, s = math.cos(q * width), math.sin(q * width)
            return -q * s + c * derivative + gamma / math.tanh(gamma * pad) * (c + s * derivative / q)

        return brentq(residual, clad + 1e-10, core - 1e-10)

    reference = WAVE / (2 * (mode(False) - mode(True)))
    half = gap / 2 + width + pad
    mesh, tie = strip(np.linspace(-half, half, 102 * n + 1))
    x = abs(mesh.points[mesh.cells, 0].mean(axis=1))
    eps = np.where((x > gap / 2) & (x < gap / 2 + width), core**2, clad**2)
    p = tie[:, 1:-1]
    a = p.T @ (mesh.mass(coefficient=eps).to_scipy() - mesh.stiffness().to_scipy() / K**2) @ p
    b = p.T @ mesh.mass().to_scipy() @ p
    modes = np.sqrt(
        np.sort(eigsh(a, k=2, M=b, sigma=core**2, v0=np.linspace(1, 2, a.shape[0]), return_eigenvectors=False))
    )
    if modes[0] <= clad:
        raise ValueError("Missing second guided mode")
    return mesh, [WAVE / (2 * np.diff(modes)[0])], [reference], 0


def annulus(n):
    inner, outer = 2e-6, 3e-6

    def trace(k):
        return j0(k * inner) * y0(k * outer) - y0(k * inner) * j0(k * outer)

    root = brentq(trace, 2.5e6, 3.5e6)
    nr, nt = 4 * n, 64 * n
    theta, r = np.meshgrid(2 * np.pi * np.arange(nt) / nt, np.linspace(inner, outer, nr + 1))
    points = np.column_stack(((r * np.cos(theta)).ravel(), (r * np.sin(theta)).ravel()))
    a = np.arange(nr * nt)
    b = a // nt * nt + (a + 1) % nt
    cells = np.vstack([np.column_stack((a, a + nt, b + nt)), np.column_stack((a, b + nt, b))])
    mesh = fem.FunctionSpace(points=points, cells=cells)
    interior = slice(nt, -nt)
    stiffness = mesh.stiffness().to_scipy()[interior, interior]
    mass = mesh.mass().to_scipy()[interior, interior]
    value = eigsh(stiffness, M=mass, k=1, sigma=0, v0=np.ones(len(points) - 2 * nt), return_eigenvectors=False)[0]
    return mesh, [2 * np.pi / np.sqrt(value)], [2 * np.pi / root], 0


def crystal(n):
    period = 600e-9
    a, b = 1.45, 2.1

    def trace(t):
        return (
            np.cos(a * t) * np.cos(b * t) - 0.5 * (a / b + b / a) * np.sin(a * t) * np.sin(b * t) - np.cos(0.8 * np.pi)
        )

    frequency = brentq(trace, 0, 0.8) * 299792458 / (np.pi * period)
    mesh = fem.rectangle_mesh(size=(period, period / 5), shape=(12 * n, 3 * n))
    eps = np.where(mesh.points[mesh.cells, 0].mean(axis=1) < period / 2, a**2, b**2)
    modes = fem.PlanarMaxwell(mesh=mesh, permittivity=eps).solve(wavevector=[0.8 * np.pi / period, 0], count=2)
    return mesh, [modes.frequency[0].real], [frequency], 0


def plasmon(n):
    metal = -10 + 0.5j
    target = np.sqrt(metal / (1 + metal))
    x = np.r_[np.linspace(-1e-6, 0, 16 * n + 1), np.linspace(0, 8e-6, 64 * n + 1)[1:]]
    mesh, p = strip(x)
    inv = np.where(mesh.points[mesh.cells, 0].mean(axis=1) < 0, 1 / metal, 1)
    a = p.T @ (mesh.mass().to_scipy() - mesh.stiffness(coefficient=inv).to_scipy() / K**2) @ p
    b = p.T @ mesh.mass(coefficient=inv).to_scipy() @ p
    indices = np.sqrt(eigvals(a.toarray(), b.toarray()))
    bound = indices[(indices.real > 1) & (indices.imag > 0) & (indices.imag < 0.1)]
    if len(bound) != 1:
        raise ValueError(f"Expected a single passive bound surface mode, got {len(bound)}")
    return mesh, [bound[0].real, bound[0].imag], [target.real, target.imag], 0


def thermal(n):
    ring = fem.Microring()
    raw = ring.thermal_mesh(sectors=16 * n, radial=n, vertical=3 * n)
    cells = raw.cells.copy()
    negative = measures(raw.points, cells) < 0
    cells[negative, :2] = cells[negative, :2][:, ::-1]
    mesh = fem.FunctionSpace(points=raw.points, cells=cells)
    power = 1e-4
    core = mesh.points[cells, 2].mean(axis=1) > 0
    volume = mesh.measures[core]
    heat = fem.ThermalSolver(mesh=mesh, conductivity=np.where(core, 130, 1.4))
    heat.set_temperature(boundary="z_min", temperature=0)
    heat.add_heat_source(power_density=core * power / volume.sum())
    rise = np.average(heat.solve().cell_values[core], weights=volume)
    length = 2 * np.pi * ring.radius
    exact = power * (ring.buried / 1.4 + ring.height / 390) / (length * ring.width)
    order = round(length * ring.index / ring.reference)
    cold = ring.group / (order / length - (ring.index - ring.group) / ring.reference)
    slope = (ring.thermo_optic + ring.index * ring.expansion) / (ring.reference * ring.group)

    def shift(t):
        return 1 / (1 / cold - t * slope) - cold

    return mesh, [shift(rise)], [shift(exact)], int(negative.sum())


CASES = {"PM01": fiber, "PM02": coupler, "PM03": annulus, "PM04": crystal, "PM05": plasmon, "PM06": thermal}


def sample(case, n):
    start = perf_counter()
    mesh, value, reference, reordered = CASES[case](n)
    elapsed = perf_counter() - start
    values = np.asarray(value, dtype=float)
    targets = np.asarray(reference, dtype=float)
    error = abs(values / targets - 1)
    if not np.all(np.isfinite(error)) or np.any(values <= 0):
        raise ValueError("Invalid photonics observable")
    return {
        "case": case,
        "factor": n,
        "nodes": len(mesh.points),
        "cells": len(mesh.cells),
        "seconds": elapsed,
        "reordered": reordered,
        "nonpositive": int(np.count_nonzero(measures(mesh.points, mesh.cells) <= 0)),
        "quality_min_p5_p50": np.percentile(mesh.cell_quality, [0, 5, 50]).tolist(),
        "value": values.tolist(),
        "reference": targets.tolist(),
        "relative_error": error.tolist(),
    }


def check(case, rows):
    if [r["factor"] for r in rows] != [1, 2, 4] or any(r["case"] != case for r in rows):
        raise ValueError("Missing refinement levels")
    values = np.asarray([r["value"] for r in rows])
    targets = np.asarray([r["reference"] for r in rows])
    if (
        values.shape != (3, len(LIMITS[case]))
        or targets.shape != values.shape
        or np.any(targets <= 0)
        or not np.allclose(targets, targets[0], rtol=1e-12, atol=0)
    ):
        raise ValueError("Inconsistent observable or reference")
    errors = abs(values / targets - 1)
    if not np.allclose(errors, [r["relative_error"] for r in rows], atol=0, rtol=1e-12):
        raise ValueError("Inconsistent archived error")

    return {
        "orientation": all(r["nonpositive"] == 0 for r in rows),
        "decreasing": bool(np.all(np.diff(errors, axis=0) < 0)),
        "accuracy": bool(np.all(values > 0) and np.isfinite(values).all() and np.all(errors[-1] <= LIMITS[case])),
    }


def run(output):
    report = {
        "protocol": "PM01-PM06",
        "environment": metadata(os.getenv("CXX", "g++")),
        "studies": {},
        "scipy": scipy.__version__,
    }
    for case in CASES:
        rows = [sample(case, n) for n in (1, 2, 4)]
        report["studies"][case] = {
            "rows": rows,
            "checks": check(case, rows),
            "raw_positive_orientation": all(r["reordered"] == 0 and r["nonpositive"] == 0 for r in rows),
            "limits": LIMITS[case],
        }
        print(case, report["studies"][case]["checks"], flush=True)
    output.parent.mkdir(exist_ok=True, parents=True)
    output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    if not all(all(study["checks"].values()) for study in report["studies"].values()):
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("build/photonics-mesh.json"))
    run(parser.parse_args().output)
