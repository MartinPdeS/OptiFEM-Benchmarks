"""Optional solver comparisons with matched physical inputs and explicit approximations."""

import numpy as np
import OptiFEM as fem


def compare(*, code, n):
    """Return matched OptiFEM and external solver observables in the declared units."""
    if code == "X02":
        from PyMieSim import Measure, PlaneWave, PolarizationState, Simulation, Sphere, ureg

        radius = 2e-7
        index = 1.2 + 0.01j
        source = PlaneWave(
            wavelength=1e-6 * ureg.meter,
            polarization=PolarizationState(angle=0 * ureg.degree),
            amplitude=1 * ureg.volt / ureg.meter,
        )
        mie = Simulation(scatterer=Sphere(diameter=2 * radius * ureg.meter, material=index, medium=1.0), source=source)
        reference = (
            np.pi
            * radius**2
            * np.array([float(mie.run(measure).magnitude) for measure in (Measure.QSCA, Measure.QABS)])
        )
        sample = fem.Sample(size=[2.16e-6] * 3, origin=[-1.08e-6] * 3)
        sample.add_box(name="inner", origin=[-0.6e-6] * 3, size=[1.2e-6] * 3)
        sample.add_sphere(name="particle", center=[0] * 3, radius=radius)
        sample.refine_region(name="particle", resolution=radius / 3)
        mesh = sample.mesh(resolution=2.16e-6 / n)
        result = fem.solve_scattering_3d(
            mesh=mesh,
            wavelength=1e-6,
            permittivity=np.where(mesh.cell_labels == 2, index**2, 1),
            pml_depth=0.48e-6,
            max_iterations=4800,
            workers=1,
        )
        return [result.scattering, result.absorption], reference
    if code == "X03":
        import MomentRT as rt

        size = np.array([2, 2, 4]) * 1e-3
        shape = (n + 1, n + 1, 4 * n + 1)
        space = fem.box_mesh(size=size, shape=shape)
        depths = space.points[space.boundary_facets, 2]
        top = np.all(depths == 0, axis=1)
        leakage = 0.5 * (top | np.all(depths == size[2], axis=1))
        field = fem.solve_diffusion(
            space=space, diffusion=1 / 3060, absorption=20, leakage=leakage, boundary_source=500 * top
        )
        units = rt.ureg
        sample = rt.StructuredMedium(origin=np.zeros(3) * units.meter, size=size * units.meter)
        sample.add_background(
            material=rt.Material(
                phase_function=rt.HenyeyGreenstein(),
                absorption=20 / units.meter,
                reduced_scattering=1000 / units.meter,
                refractive_index=1.4,
            )
        )
        mesh = rt.CartesianMesh.from_sample(sample=sample, shape=shape)
        faces = {face: rt.ReflectingBoundary() for face in ("x_min", "x_max", "y_min", "y_max")}
        faces.update(z_min=rt.RobinBoundary(effective_reflectance=0), z_max=rt.RobinBoundary(effective_reflectance=0))
        light = rt.UniformSurfaceSource(face="z_min", wavelength=970 * units.nm, optical_power=0.001 * units.watt)
        result = rt.Simulation(medium=sample, mesh=mesh, source=light, solver=rt.P1(boundaries=faces)).run()
        return np.mean(field), np.mean(result.fluence.values.to("W/m^2").magnitude)
    if code == "X04":
        # Separate tessellations of a unit cube. Gmsh's own volume integration is the comparator.
        with fem.CAD(unit=1) as cad:
            solid = cad.occ.addBox(0, 0, 0, 1, 1, 1)
            cad.generate(regions={"cube": [solid]}, spacing=1 / n)
            tags = cad.model.mesh.getElements(3)[1][0]
            reference = cad.model.mesh.getElementQualities(tags, "volume").sum()
        return fem.box_mesh(size=(1, 1, 1), shape=(n + 1,) * 3).measures.sum(), reference
    from scipy.integrate import solve_bvp, solve_ivp
    from scipy.optimize import brentq

    if code == "X05":
        mesh = fem.rectangle_mesh(size=(1, 0.25), shape=(n, 4))
        thermal = fem.ThermalSolver(mesh=mesh, conductivity=2)
        thermal.set_temperature(boundary="x_min", temperature=300)
        thermal.set_robin(boundary="x_max", coefficient=4, ambient=300)
        thermal.add_heat_source(power_density=12)
        grid = np.linspace(0, 1, 20)
        profile = solve_bvp(
            lambda x, y: np.vstack([y[1], -6 * np.ones_like(x)]),
            lambda a, b: np.array([a[0], 2 * b[1] + 4 * b[0]]),
            grid,
            np.zeros((2, 20)),
            tol=1e-10,
        )
        if not profile.success:
            raise RuntimeError(profile.message)
        return np.average(thermal.solve().cell_values, weights=mesh.measures) - 300, profile.sol.integrate(0, 1)[0]
    if code == "X06":
        mesh = fem.rectangle_mesh(size=(1, 1), shape=(5, 5))
        model = fem.reaction_diffusion(mesh=mesh, diffusivity=0.02, reaction="-k*u*u", rates={"k": 0.5})
        result = list(model.integrate(initial=1.0, times=np.linspace(0, 2, n + 1), theta=0.5))[-1]
        reference = solve_ivp(lambda t, y: -0.5 * y**2, (0, 2), [1.0], method="DOP853", rtol=1e-11, atol=1e-13)
        if not reference.success:
            raise RuntimeError(reference.message)
        return result.values.mean(), reference.y[0, -1]
    if code == "X07":
        mesh = fem.rectangle_mesh(size=(1, 1), shape=(8, 8))
        velocity = np.column_stack((0.5 - mesh.points[:, 1], mesh.points[:, 0] - 0.5))
        path = fem.trace_particles(mesh=mesh, velocity=velocity, seeds=[[0.75, 0.5]], duration=2, steps=n)
        reference = solve_ivp(
            lambda t, y: [0.5 - y[1], y[0] - 0.5], (0, 2), [0.75, 0.5], method="DOP853", atol=1e-13, rtol=1e-11
        )
        if not reference.success:
            raise RuntimeError(reference.message)
        return path["positions"][-1, 0], reference.y[:, -1]
    if code == "X08":
        from OptiFEM.experiments import response

        force = 8.8541878128e-12 * 1e-8 * 4**2 / 2
        return response(study="mems", x=4, y=2e-6), brentq(
            lambda z: z * (2e-6 - z) ** 2 - force, 0, 2e-6 / 3, xtol=1e-20
        )
    if code == "X09":
        from scipy.linalg import eigh_tridiagonal

        mesh = fem.box_mesh(size=(1, 0.06, 0.07), shape=(n + 1, 4, 4))
        frequency, _, _ = fem.acoustic_resonance(space=mesh, speed=340, target=510)
        # Cell-centred Neumann finite differences with reflecting ghost cells.
        diagonal = np.full(2048, 2.0)
        diagonal[[0, -1]] = 1
        eigen = eigh_tridiagonal(diagonal, -np.ones(2047), eigvals_only=True, select="i", select_range=(3, 3))[0]
        return frequency, 340 * 2048 * np.sqrt(eigen) / (2 * np.pi)
    if code == "X10":
        from scipy.sparse import diags, kronsum
        from scipy.sparse.linalg import spsolve

        mesh = fem.rectangle_mesh(size=(2, 1), shape=(2 * n, n))
        _, rate = fem.duct_flow(space=mesh, viscosity=1, pressure_drop_per_length=1)
        matrices = [diags([-1.0, 2.0, -1.0], [-1, 0, 1], shape=(size, size)) for size in (255, 127)]
        matrix = kronsum(*matrices)
        return rate, spsolve(matrix, np.ones(matrix.shape[0])).sum() / 128**4
    raise KeyError(code)
