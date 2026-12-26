"""Additional coupled and manufactured assembly benchmarks."""

import numpy as np
import OptiFEM as fem
from math import exp, pi
from OptiFEM.experiments import response

SECTIONS = {
    "C02": ("Round pin", pi * 0.45**2),
    "C03": ("Annular sleeve", pi * (0.45**2 - 0.25**2)),
    "C04": ("Angle bracket", 0.75),
    "C05": ("Box section", 0.75),
    "C06": ("Open channel", 0.625),
    "C07": ("Four-port manifold", 1 - 4 * pi * 0.12**2),
    "C08": ("Cooling fins", 0.7),
    "C09": ("I section", 0.625),
    "C10": ("Three-layer stack", 1.0),
}


def coupled(*, code, n):
    """Return a coupled observable and its independent limiting solution."""
    if code == "M03":
        mesh = fem.box_mesh(size=(0.01, 0.001, 0.001), shape=(n, 3, 3))
        heat = fem.ThermalSolver(mesh=mesh, conductivity=1)
        heat.set_temperature(boundary="x_min", temperature=300)
        heat.set_temperature(boundary="x_max", temperature=320)
        solid = fem.ElasticSolid(space=mesh, young=70e9, poisson=0, clamp="x_min")
        field = solid.solve(temperature_change=heat.solve().cell_values - 300, expansion=1e-5)
        weights = mesh.integral_weights(
            boundary=True,
            coefficient=np.isin(np.arange(len(mesh.boundary_facets)), mesh.face_indices(name="x_max")).astype(float),
        )
        return np.average(field.displacement[:, 0], weights=weights), 1e-6
    if code == "M04":
        ring = fem.Microring()
        result = ring.study(sectors=n, power=1e-4, tolerance=0)
        rise = 1e-4 * (ring.buried / 1.4 + ring.height / 390) / (2 * pi * ring.radius * ring.width)
        cold = result["cold"]
        slope = (ring.thermo_optic + ring.index * ring.expansion) / (ring.reference * ring.group)
        return result["hot"] - cold, 1 / (1 / cold - rise * slope) - cold
    mesh = fem.rectangle_mesh(size=(1, 1), shape=(n, n))
    x = mesh.points[:, 0]
    if code == "M05":
        heat = fem.ThermalSolver(mesh=mesh, conductivity=2)
        for wall in ("x_min", "x_max"):
            heat.set_temperature(boundary=wall, temperature=300)
        heat.add_heat_source(power_density=240)
        rise = np.average(heat.solve().cell_values, weights=mesh.measures) - 300
        return response(study="switch", x=rise, y=1e-4), np.sin(pi * 1.86e-4 * 10 * 1e-4 / 1.55e-6) ** 2
    if code == "M06":
        flow = fem.laminar_flow(
            mesh=mesh,
            viscosity=1,
            density=1,
            boundary_velocity=np.column_stack((mesh.points[:, 1], np.zeros_like(x)))[np.unique(mesh.boundary_facets)],
        )
        path = fem.trace_particles(mesh=mesh, velocity=flow.velocity, seeds=[[0.1, 0.4]], duration=1, steps=n)
        return path["positions"][-1, 0, 0], 0.5
    if code == "M07":
        velocity = np.zeros_like(mesh.points)
        path = fem.trace_particles(
            mesh=mesh,
            velocity=velocity,
            seeds=[[0.5, 0.5]],
            duration=0.1,
            steps=n,
            diameter=1e-4,
            particle_density=1200,
            gravity=[0, -9.81],
        )
        tau = 1200 * 1e-8 / 0.018
        return 0.5 - path["positions"][-1, 0, 1], 200 * 9.81 * 1e-8 / 0.018 * (0.1 - tau * (1 - exp(-0.1 / tau)))
    if code == "M08":
        force = fem.particle_force_density(mesh=mesh, pressure=1e5 * x, compressibility_contrast=0.5)
        return np.average(force[:, 0], weights=mesh.measures), -0.5e10 / (4 * 1000 * 1500**2)
    if code == "M09":
        force = fem.particle_force_density(mesh=mesh, voltage=x**2, permittivity=1e-9, factor=0.5)
        centers = x[mesh.cells].mean(axis=1)
        mask = (centers > 0.25) & (centers < 0.75)
        return np.average(force[mask, 0], weights=mesh.measures[mask]), 3e-9
    if code == "M10":
        field = fem.ElectrostaticSolver(mesh=mesh, permittivity=1)
        field.set_voltage(boundary="x_min", voltage=0)
        field.set_voltage(boundary="x_max", voltage=0.025)
        density, _ = fem.carrier_transport(
            space=mesh,
            potential=field.solve().potential,
            thermal_voltage=0.025,
            mobility=0.2,
            contacts={"x_min": 1, "x_max": exp(1)},
        )
        return density @ mesh.integral_weights(), exp(1) - 1
    raise KeyError(code)
