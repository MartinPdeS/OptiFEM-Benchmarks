"""Small deterministic OptiFEM studies in SI units, adapted from the MIT engine verification suite."""

from dataclasses import dataclass
from pathlib import Path
from math import sinh, acos, exp, hypot, pi, sqrt, tanh
import numpy as np
import OptiFEM as fem


@dataclass(frozen=True)
class Case:
    """Describe the reported observable, relative tolerance and refinement schedule."""

    title: str
    unit: str
    reference: float | tuple | None
    limit: float
    method: str
    levels: tuple = (8, 16, 32)
    axis: str = "grid resolution"
    trend: bool = False
    source: str = ""


CATEGORIES = {
    "A": "Analytical",
    "E": "Experimental",
    "M": "Multiphysics",
    "X": "Cross-solver",
    "C": "CAD",
}
RING_SOURCE = "https://pure.strath.ac.uk/ws/portalfiles/portal/51467231/Wang_etal_SB_2016_Subwavelength_grating_devices_in_silicon_photonics.pdf#page=9"
TUBE_SOURCE = "https://www.acs.psu.edu/drussell/publications/hologram-ajp-3.pdf#page=2"
CASES = {
    "A01": Case(
        "Slab heat flux",
        "W/m²",
        10,
        1e-8,
        "Fourier law with k = 2 and a 5 K drop across 1 m.",
    ),
    "A02": Case(
        "Convective wall rise",
        "K",
        22,
        1e-8,
        "At 2000 W/m² the film and 2 mm slab contribute 20 K and 2 K.",
    ),
    "A03": Case(
        "Internal heating · mean rise",
        "K",
        16 / 24,
        0.002,
        "Integrate q x(1−x)/(2k) with q = 16 and k = 2.",
        trend=True,
    ),
    "A04": Case(
        "Box Poisson · peak",
        "K",
        1,
        0.001,
        "Unit cube, homogeneous walls, source 6π² sin(πx) sin(πy) sin(πz), k = 2.",
        axis="intervals",
        trend=True,
    ),
    "A05": Case(
        "Nonlinear heat capacity",
        "K",
        100 * (sqrt(1.2) - 1),
        1e-6,
        "Integrate 4(1 + 0.01 ΔT) dT = 40 dt for 1 s. Uniform insulated sample.",
    ),
    "A06": Case(
        "Parallel plate field",
        "V/m",
        -3,
        1e-8,
        "Signed y component for a 3 V increase over 1 m.",
    ),
    "A07": Case(
        "Layered capacitor charge",
        "C/m",
        4 * 8.8541878188e-12,
        1e-8,
        "Two 1 µm dielectrics in series, εr = 2 and 4, height 1 µm at 3 V.",
    ),
    "A08": Case(
        "Resistor power",
        "W/m",
        2,
        1e-8,
        "Unit square, conductivity 2 S/m and 1 V bias. Power per depth from V²/R.",
    ),
    "A09": Case(
        "Distributed current injection",
        "W/m",
        1,
        0.002,
        "Grounded ends, σ = 3 and source 6. Integrate 3(1−2x)² over the unit square.",
        trend=True,
    ),
    "A10": Case(
        "Electron equilibrium",
        "m⁻³",
        exp(1),
        1e-7,
        "Boltzmann density at x = 1 m in a 2 m domain with potential gradient 25 mV/m and thermal voltage 25 mV.",
    ),
    "A11": Case(
        "Couette mean velocity",
        "m/s",
        0.5,
        1e-6,
        "Boundary velocity (y,0) on the unit square gives a linear shear profile.",
        (4, 8, 12),
    ),
    "A12": Case(
        "Square duct flow",
        "m³/s",
        (1 - 192 / pi**5 * sum(tanh(i * pi / 2) / i**5 for i in range(1, 100, 2))) / 12,
        0.005,
        "Unit square duct with pressure gradient magnitude 2 and viscosity 2. Integrate the odd Fourier series through harmonic 99.",
        trend=True,
    ),
    "A13": Case(
        "Logistic reaction",
        "1",
        1 / (1 + 4 * exp(-1)),
        0.0002,
        "Uniform initial fraction 0.2, rate 1/s, trapezoidal integration to 1 s.",
        axis="time steps",
        trend=True,
    ),
    "A14": Case(
        "Neo-Hookean bar extension",
        "m",
        0.125 + sqrt(1 + 0.125**2) - 1,
        1e-6,
        "Unit bar at zero Poisson ratio under traction E/8. Solve λ−1/λ = 1/4.",
        (3, 4, 5),
    ),
    "A15": Case(
        "PEC guide · second mode",
        "rad/m",
        sqrt((2 * pi) ** 2 - (2 * pi / 1.2) ** 2),
        0.005,
        "At λ = 1 m subtract the second transverse wavenumber squared from k₀².",
        trend=True,
    ),
    "A16": Case(
        "Bragg X band edge",
        "1",
        acos(2 / 3) / pi,
        0.02,
        "Equal half-period layers of indices 1 and 2. Transfer matrix gives cos(π f a/c) = 2/3.",
        (1, 2, 3),
        "Fourier cutoff",
        True,
    ),
    "A17": Case(
        "TEM transmission",
        "1",
        1,
        0.005,
        "One vacuum wavelength. Measure complex S21 error from unity including phase.",
        (3, 5, 9),
        "transverse resolution",
        True,
    ),
    "A18": Case(
        "PEC cavity resonance",
        "Hz",
        (299792458 * hypot(1, 1 / 0.8) / (2 * (1.5 + 0.01j) ** 0.5)).real,
        0.012,
        "Real part of the rectangular cavity (1,1,0) resonance at εr = 1.5 + 0.01i.",
        (3, 4, 5),
    ),
    "A19": Case(
        "Vacuum Bloch dispersion",
        "Hz",
        299792458 * hypot(0.5, 1, -0.4) / (2 * pi),
        0.006,
        "Larger absolute frequency deviation of two transverse polarizations at k = (0.5,1,−0.4) rad/m.",
        (3, 4, 5),
    ),
    "A20": Case(
        "Optical diffusion · exit fluence",
        "W/m²",
        1 / sinh(1),
        0.002,
        "Unit length, D = 1 m and absorption 1/m. Unit inward flux at entrance, reflecting elsewhere. Solution cosh(1−z)/sinh(1).",
        (4, 8, 16),
        "axial intervals",
        True,
    ),
    "C01": Case(
        "STEP · bored two-part conductor",
        "W",
        (1 - pi * 0.2**2) * 1e-3 / 1.5,
        0.008,
        "Two 1 mm cubes in series with a 0.2 mm radius offset through bore. Conductivities 1 and 2 S/m. Compare power at 1 V to V²/R using net area. Known failure in OptiFEM 0.29.0: assembly_mesh rejects bore terminal area at spacing 0.25 mm. This study selects x extrema instead.",
        (4, 8, 16),
        "target intervals per mm",
        True,
    ),
    "E01": Case(
        "Microring spacing",
        "nm",
        (9.8, 5.8),
        0.02,
        "Wang et al. Table 1. Fit group index only at 20 µm (7.3 nm), test 15 and 25 µm. Worst relative error. No field or Q validation.",
        (1,),
        "closed form",
        False,
        RING_SOURCE,
    ),
    "M01": Case(
        "Joule heating · mean rise",
        "K",
        4 / 24,
        0.002,
        "Unit square, σ = 4, bias 1 V, k = 2. Transfer computed heating to a slab with both terminals at 300 K. Mean rise σV²/(12k).",
        trend=True,
    ),
    "M02": Case(
        "Piezoelectric extension",
        "m",
        2e-8,
        1e-7,
        "Prescribed axial field 10 kV/m, d = 200 pm/V, length 1 cm. One-way electric strain.",
        (4, 6, 8),
    ),
    "X01": Case(
        "Fiber LP01 · PyFiberModes",
        "1",
        None,
        5e-8,
        "SMF28 at 1550 nm. Match core radius and indices, compare effective index. OptiFEM truncates the cladding at 8 core radii.",
        (4, 6, 8),
        "core resolution",
    ),
    "E02": Case(
        "Acoustic tube · measured peak",
        "Hz",
        1698,
        0.015,
        "Rigid 0.61 m tube. Target the sixth axial mode from geometry, compare to 1698 Hz (2 Hz resolution). Numerical limit 1681.97 Hz at c = 342 m/s.",
        (48, 96, 192),
        "axial intervals",
        False,
        TUBE_SOURCE,
    ),
}


def evaluate(*, code, level):
    """Return one observable and its independent target in the case units."""
    case = CASES[code]
    reference = case.reference
    n = level
    if code in {
        "A01",
        "A02",
        "A03",
        "A05",
        "A06",
        "A07",
        "A08",
        "A09",
        "A10",
        "A11",
        "A12",
        "A13",
        "M01",
    }:
        size = {"A02": (0.002, 0.001), "A07": (2e-6, 1e-6), "A10": (2, 1)}.get(code, (1, 1))
        shape = (8, 8) if code == "A13" else (n, n)
        mesh = fem.rectangle_mesh(size=size, shape=shape)
    if code in {"A01", "A02", "A03", "M01"}:
        heat = fem.ThermalSolver(mesh=mesh, conductivity=2)
        if code == "A02":
            heat.set_neumann(boundary="x_min", flux=2000)
            heat.set_robin(boundary="x_max", coefficient=100, ambient=300)
            value = heat.solve().temperature.max() - 300
        else:
            heat.set_temperature(boundary="x_min", temperature=300)
            heat.set_temperature(boundary="x_max", temperature=295 if code == "A01" else 300)
            if code == "M01":
                current = fem.CurrentSolver(mesh=mesh, conductivity=4)
                current.set_voltage(boundary="x_min", voltage=1)
                current.set_voltage(boundary="x_max", voltage=0)
                heat.add_joule_heating(current=current.solve())
            if code == "A03":
                heat.add_heat_source(power_density=16)
            result = heat.solve()
            value = (
                result.flux[:, 0].mean()
                if code == "A01"
                else np.average(result.cell_values, weights=mesh.measures) - 300
            )
    elif code == "A04":
        sine = np.sin(np.linspace(0, pi, n + 1))
        source = 6 * pi**2 * sine[:, None, None] * sine[None, :, None] * sine
        value = fem.BoxPoisson(size=(1, 1, 1), shape=(n + 1,) * 3).solve(source=source, coefficient=2).max()
    elif code == "A05":
        value = (
            fem.EnthalpyHeat(mesh=mesh, conductivity=2, capacity=4, slope=0.01, reference=300)
            .solve(initial=300, step=1, source=40)
            .values.mean()
            - 300
        )
    elif code in {"A06", "A07"}:
        x = mesh.points[:, 0]
        if code == "A06":
            solver = fem.ElectrostaticSolver(mesh=mesh, permittivity=1)
            solver.set_voltage(boundary="y_min", voltage=0)
            solver.set_voltage(boundary="y_max", voltage=3)
            value = solver.solve().electric_field[:, 1].mean()
        else:
            solver = fem.ElectrostaticSolver(
                mesh=mesh,
                permittivity=np.where(x[mesh.cells].mean(axis=1) < 1e-6, 2.0, 4.0),
            )
            solver.set_voltage(boundary="x_min", voltage=3)
            solver.set_voltage(boundary="x_max", voltage=0)
            value = solver.solve().reactions[x == 0].sum()
    elif code in {"A08", "A09"}:
        solver = fem.CurrentSolver(mesh=mesh, conductivity=2 if code == "A08" else 3)
        solver.set_voltage(boundary="x_min", voltage=int(code == "A08"))
        solver.set_voltage(boundary="x_max", voltage=0)
        if code == "A09":
            solver.add_source(density=6)
        value = solver.solve().dissipated_power
    elif code == "A10":
        x = mesh.points[:, 0]
        density, _ = fem.carrier_transport(
            space=mesh,
            potential=0.025 * x,
            thermal_voltage=0.025,
            mobility=0.2,
            species="electron",
            contacts={"x_min": 1, "x_max": exp(2)},
        )
        value = density[x == 1].mean()
    elif code == "A11":
        velocity = np.zeros_like(mesh.points)
        velocity[:, 0] = mesh.points[:, 1]
        value = (
            fem.laminar_flow(
                mesh=mesh,
                viscosity=1,
                density=1,
                boundary_velocity=velocity[np.unique(mesh.boundary_facets)],
            )
            .velocity[:, 0]
            .mean()
        )
    elif code == "A12":
        _, value = fem.duct_flow(space=mesh, viscosity=2, pressure_drop_per_length=2)
    elif code == "A13":
        model = fem.reaction_diffusion(mesh=mesh, diffusivity=0.02, reaction="k*u*(1-u)", rates={"k": 1.0})
        value = list(model.integrate(initial=0.2, times=np.linspace(0, 1, n + 1), theta=0.5))[-1].values.mean()
    elif code == "A14":
        mesh = fem.box_mesh(size=(1, 1, 1), shape=(n,) * 3)
        mask = np.zeros(len(mesh.boundary_facets))
        mask[mesh.face_indices(name="x_max")] = 1
        force = mesh.integral_weights(boundary=True, coefficient=mask)[:, None] * np.array([125000, 0, 0])
        value = (
            fem.ElasticSolid(space=mesh, young=1e6, poisson=0, clamp="x_min")
            .finite_strain(forces=force)
            .displacement[:, 0]
            .max()
        )
    elif code == "A15":
        mesh = fem.rectangle_mesh(size=(1, 1.2), shape=(n, n))
        value = fem.PlanarMaxwell(mesh=mesh, permittivity=1).ports(wavelength=1).beta[1]
    elif code == "A16":
        value = (
            fem.solve_bloch_3d(
                periods=[1] * 3,
                permittivity=np.array([1.0, 4.0])[:, None, None],
                wavevectors=[[0.5, 0, 0]],
                cutoff=n,
            ).frequency[0, 0]
            / 299792458
        )
    elif code == "A17":
        mesh = fem.box_mesh(size=[0.3, 0.25, 1], shape=(n, n, 2 * n - 1))
        value = fem.solve_maxwell_3d(mesh=mesh, wavelength=1.0, solver="matrix_free", rtol=1e-9).s21
    elif code in {"A18", "A19"}:
        mesh = fem.box_mesh(size=(1, 0.8, 0.6), shape=(n,) * 3)
        if code == "A18":
            value = (
                fem.MaxwellVolume(mesh=mesh, permittivity=1.5 + 0.01j)
                .modes(target=reference * 0.995, count=1)
                .frequency[0]
                .real
            )
        else:
            modes = fem.MaxwellVolume(mesh=mesh, wavevector=[0.5, 1, -0.4]).modes(target=reference * 0.995, count=2)
            value = modes.frequency[np.argmax(abs(modes.frequency - reference))].real
    elif code == "A20":
        mesh = fem.box_mesh(size=(0.2, 0.2, 1), shape=(5, 5, n + 1))
        entrance = (mesh.points[mesh.boundary_facets, 2] == 0).all(axis=1)
        field = fem.solve_diffusion(
            space=mesh,
            diffusion=1,
            absorption=1,
            leakage=np.zeros(len(entrance)),
            boundary_source=entrance.astype(float),
        )
        value = field[mesh.points[:, 2] == 1].mean()
    elif code == "C01":
        with fem.CAD(unit=1e-3) as cad:
            tags = cad.import_step(path=Path(__file__).with_name("bored.step"))
            parts = dict(
                zip(
                    ("left", "right"),
                    sorted(tags, key=lambda tag: cad.occ.getCenterOfMass(3, tag)[0]),
                    strict=True,
                )
            )
            mesh = cad.mesh(
                regions={name: [tag] for name, tag in parts.items()},
                spacing=1 / n,
                curvature=3 * n,
            )
        facets = {"left": "x_min", "right": "x_max"}
        sigma = np.array([{"left": 1.0, "right": 2.0}[mesh.region_names[i]] for i in mesh.cell_labels])
        solver = fem.CurrentSolver(mesh=mesh, conductivity=sigma)
        solver.set_voltage(boundary=facets["left"], voltage=1)
        solver.set_voltage(boundary=facets["right"], voltage=0)
        value = solver.solve().dissipated_power
    elif code == "E01":
        group = 1550e-9**2 / (2 * pi * 20e-6 * 7.3e-9)
        value = [
            fem.Microring(radius=r * 1e-6, width=500e-9, height=220e-9, gap=640e-9, group=group).free_spectral_range
            * 1e9
            for r in (15, 25)
        ]
        reference = case.reference
    elif code == "E02":
        mesh = fem.box_mesh(size=(0.61, 0.064, 0.07), shape=(n + 1, 4, 4))
        value, _, _ = fem.acoustic_resonance(space=mesh, speed=342, target=6 * 342 / (2 * 0.61))
    elif code == "M02":
        mesh = fem.box_mesh(size=(0.01, 0.001, 0.001), shape=(n, 3, 3))
        tensor = np.zeros((3, 3, 3))
        tensor[0, 0, 0] = 2e-10
        value = (
            fem.ElasticSolid(space=mesh, young=70e9, poisson=0.3, clamp="x_min")
            .actuator(electric_field=[1e4, 0, 0], piezoelectric=tensor)
            .displacement[:, 0]
            .max()
        )
    elif code == "X01":
        from PyFiberModes import LP01
        from PyFiberModes.fiber import load_fiber
        from PyFiberModes.units import ureg

        radius = 4.1e-6
        clad = 1.444023621703261
        core = hypot(clad, 0.14)
        fiber = load_fiber(fiber_name="SMF28", wavelength=1550e-9 * ureg.meter, add_air_layer=False)
        np.testing.assert_allclose(fiber.index_list.magnitude, [core, clad], rtol=1e-10, atol=0)
        np.testing.assert_allclose(fiber.radius.to("m").magnitude, [radius], rtol=1e-10, atol=0)
        reference = fiber.get_effective_index(mode=LP01).magnitude
        mesh = fem.fiber_mesh(core_radius=radius, outer_radius=8 * radius, resolution=n, order=2)
        in_core = np.linalg.norm(mesh.points, axis=1)[mesh.cells[:, :3]].max(axis=1) <= radius * (1 + 1e-12)
        value = fem.solve_modes(
            space=mesh,
            wavelength=1550e-9,
            refractive_index=np.where(in_core, core, clad),
        )[0][0]
    else:
        raise KeyError(code)
    return value, reference
