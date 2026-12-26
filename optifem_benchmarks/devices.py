"""Engineering fixtures with independently derived reference observables."""

import numpy as np
import OptiFEM as fem


def evaluate_device(*, code, level, capture=None):
    """Compare a device observable to a closed-form target at a given refinement level."""
    if code in ("F06", "F07"):
        from OptiFEM.contact import solve_contact

        with fem.CAD() as cad:
            lower = cad.occ.addBox(0, 0, 0, 200, 200, 100)
            upper = cad.occ.addBox(0, 0, 100, 200, 200, 200)
            mesh = cad.mesh(regions={"lower": [lower], "upper": [upper]}, spacing=100 / level)
        area = (200e-6) ** 2
        if code == "F06":
            contact = solve_contact(
                space=mesh,
                physics="electrical",
                properties=[5.8e7, 3.5e7],
                interfaces={(0, 1): 1e-10},
                axis=2,
                load=1e-3,
            )
            return abs(contact["reaction"]), 1e-3 * area / (100e-6 / 5.8e7 + 200e-6 / 3.5e7 + 1e-10)
        contact = solve_contact(
            space=mesh,
            physics="mechanical",
            properties=[[2e9, 0], [4e9, 0]],
            interfaces={(0, 1): "frictionless"},
            axis=2,
            load=1e-7,
        )
        return abs(contact["reaction"]), area * 1e-7 / (100e-6 / 2e9 + 200e-6 / 4e9)
    if code == "F08":
        length = 1e-3
        mesh = fem.rectangle_mesh(size=(length, length / 4), shape=(12 * level, 3 * level))
        temperature = fem.ThermalSolver(mesh=mesh, conductivity=2)
        problem = temperature.transient_problem(heat_capacity=2e6)
        profile = np.cos(np.pi * mesh.points[:, 0] / length)
        initial = 310 + 10 * profile
        elapsed = 0.1
        for state in problem.integrate(initial=initial, times=np.linspace(0, elapsed, 10 * level + 1), theta=0.5):
            pass
        amplitude = (state.values - 310) @ profile / (profile @ profile)
        return amplitude, 10 * np.exp(-1e-6 * (np.pi / length) ** 2 * elapsed)
    if code == "F09":
        mesh = fem.box_mesh(size=(1, 0.1, 0.1), shape=(12 * level + 1, 3, 3))
        pressure = fem.acoustic_pressure(space=mesh, speed=340, frequency=50, drive="x_min")
        return abs(pressure[mesh.points[:, 0] == 1].mean()), 1 / np.cos(2 * np.pi * 50 / 340)
    if code != "F10":
        raise ValueError("Unknown device")
    length, height = 20e-6, 2e-6
    mesh = fem.rectangle_mesh(size=(length, height), shape=(20 * level, 4 * level))
    electrical = fem.CurrentSolver(mesh=mesh, conductivity=400)
    electrical.set_voltage(boundary="x_min", voltage=1)
    electrical.set_voltage(boundary="x_max", voltage=0)
    current = electrical.solve()
    thermal = fem.ThermalSolver(mesh=mesh, conductivity=2)
    thermal.set_robin(boundary="y_min", coefficient=1e5, ambient=300)
    thermal.add_joule_heating(current=current)
    heat = thermal.solve()
    if capture is not None:
        capture.update(points=mesh.points, cells=mesh.cells, field=heat.cell_values - 300, unit="K")
    rise = (heat.cell_values - 300) @ mesh.measures / mesh.measures.sum()
    return rise, (400 / length**2) * (height / 1e5 + height**2 / 6)
