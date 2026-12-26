"""Time the constrained solver callback separately on the development engine."""

import cProfile
import json
import numpy as np
import OptiFEM as fem
from time import perf_counter

if __name__ == "__main__":
    mesh = fem.box_mesh(size=[1.0, 0.5, 0.5], shape=[89, 45, 45])
    electric = fem.CurrentSolver(mesh=mesh, conductivity=2.0)
    heat = fem.ThermalSolver(mesh=mesh, conductivity=1.0)
    for name, value in (("x_min", 0.0), ("x_max", 1.0)):
        electric.set_voltage(boundary=name, voltage=value)
        heat.set_temperature(boundary=name, temperature=0.0)
    fields = []
    measurements = {}
    for label, solver, options in [("dc", electric, {"preconditioner": "amg"}), ("heat", heat, {"matrix_free": True})]:
        if label == "heat":
            start = perf_counter()
            heat.add_joule_heating(current=fields[0])
            measurements["transfer_s"] = perf_counter() - start
        profiler = cProfile.Profile()
        start = perf_counter()
        fields.append(profiler.runcall(solver.solve, backend="cpu", **options))
        total = perf_counter() - start
        stats = profiler.getstats()
        (callback,) = [row for row in stats if getattr(row.code, "co_name", None) == "solve_constrained"]
        (iteration,) = [row for row in stats if row.code == fem.LinearSolver.solve.__code__]
        assert callback.callcount == iteration.callcount == 1
        measurements[label] = {
            "total_s": total,
            "outside_callback_s": total - callback.totaltime,
            "callback_setup_s": callback.totaltime - iteration.totaltime,
            "linear_solve_s": iteration.totaltime,
        }
    x = mesh.points[:, 0]
    np.testing.assert_allclose(fields[1].temperature, x * (1 - x), atol=1e-3, rtol=0)
    np.testing.assert_allclose([fields[0].dissipated_power, -fields[1].reactions.sum()], 0.5, rtol=1e-6)
    print(json.dumps(measurements))
