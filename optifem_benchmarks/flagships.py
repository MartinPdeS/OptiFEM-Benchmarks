"""Engineering verification problems. Inputs use SI units throughout."""

import numpy as np
import OptiFEM as fem
from scipy import sparse
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from scipy.sparse.linalg import eigs, eigsh


def cavity(*, level, capture=None):
    """Return normal-incidence defect wavelength (m) and its exact quarter-wave value."""
    design = 1.55e-6
    mirror = [1.45, 3.4] * 5
    indices = np.array([*mirror, 3.4, *mirror[::-1]])
    slices = np.full(len(indices), 4 * level)
    slices[len(mirror)] *= 2
    material = np.repeat(indices, slices)
    lengths = design / (16 * level * material)
    x = np.r_[0, np.cumsum(lengths)]
    strip = fem.rectangle_mesh(size=(1.0, 1.0), shape=(len(x) - 1, 1))
    column = np.rint(strip.points[:, 0] * (len(x) - 1)).astype(int)
    points = strip.points.copy()
    points[:, 0] = x[column]
    points[:, 1] *= design
    mesh = fem.FunctionSpace(points=points, cells=strip.cells)
    # Tie both rows for the normal-incidence subspace and enforce E=0 on the end mirrors.
    project = sparse.csr_matrix((np.ones(len(column)), (np.arange(len(column)), column)), shape=(len(column), len(x)))[
        :, 1:-1
    ]
    eps = material[column[mesh.cells].min(axis=1)] ** 2
    stiffness = project.T @ mesh.stiffness().to_scipy() @ project
    mass = project.T @ mesh.mass(coefficient=eps).to_scipy() @ project
    values, vectors = eigsh(
        stiffness, M=mass, k=1, sigma=(2 * np.pi / design) ** 2, v0=np.random.default_rng(42).normal(size=len(x) - 2)
    )
    wave = 2 * np.pi / np.sqrt(values[0])
    field = np.r_[0, vectors[:, 0], 0]
    if abs(field[len(x) // 2]) < 0.9 * abs(field).max():
        raise ValueError("Nearest mode is not concentrated in the defect.")
    if capture is not None:
        capture.update(
            label="Normalized electric intensity along the stack",
            axis="Position (µm)",
            x=x * 1e6,
            y=(field / abs(field).max()) ** 2,
        )
    return wave, design


def ring(*, level, capture=None):
    """Return mean core heating (K) and resonance shift (m) for a self-heated ring."""
    device = fem.Microring()
    mesh = device.thermal_mesh(sectors=16 * level, radial=level, vertical=3 * level)
    core = mesh.points[mesh.cells, 2].mean(1) > 0
    volume = mesh.measures[core]
    heat = fem.ThermalSolver(mesh=mesh, conductivity=np.where(core, 130.0, 1.4))
    heat.set_temperature(boundary="z_min", temperature=0.0)
    heat.add_heat_source(power_density=core / volume.sum())
    resistance = np.average(heat.solve().cell_values[core], weights=volume)
    length = 2 * np.pi * device.radius
    exact = (device.buried / 1.4 + device.height / (3 * 130)) / (length * device.width)
    order = round(length * device.index / device.reference)
    cold = device.group / (order / length - (device.index - device.group) / device.reference)
    drive = cold - 4e-11
    slope = device.thermo_optic + device.index * device.expansion
    heater, pump = 30e-6, 120e-6
    rise = 0.0
    for _ in range(100):
        deposited = heater + pump * (1 - abs(device.transfer(wavelengths=drive, rise=rise)) ** 2)
        update = 0.5 * (rise + resistance * deposited)
        if abs(update - rise) < 1e-10:
            break
        rise = update
    else:
        raise RuntimeError("Thermo-optic feedback did not settle.")
    shifted = 1 / (1 / cold - slope * rise / (device.group * device.reference))
    # Independent power balance from geometric summation of circulating amplitudes.
    transmission = 1 - device.coupling * np.exp(-device.gap / device.decay)
    survival = 10 ** (-device.loss * length / 10)

    def balance(temperature):
        phase = 2 * np.pi * length * (device.group * (1 / drive - 1 / cold) + slope * temperature / device.reference)
        absorption = (
            (1 - survival)
            * (1 - transmission)
            / (1 + transmission * survival - 2 * np.sqrt(transmission * survival) * np.cos(phase))
        )
        return temperature - exact * (heater + pump * absorption)

    target = brentq(balance, 0, exact * (heater + pump))
    delta = (
        brentq(
            lambda nm: length
            * ((device.index - device.group + slope * target) / device.reference + device.group / (cold + nm * 1e-9))
            - order,
            -5,
            5,
        )
        * 1e-9
    )
    if capture is not None:
        offset = np.linspace(-0.8, 1.8, 241)
        capture.update(
            label="Hot through power fraction",
            axis="Offset from cold resonance (nm)",
            x=offset,
            y=abs(device.transfer(wavelengths=cold + offset * 1e-9, rise=rise)) ** 2,
        )
    return [rise, shifted - cold], [target, delta]


def cytometer(*, level, capture=None):
    """Compare outlet rate, lateral span and mean transit time against flux and trajectory checks."""
    result = fem.sheath_study(sample_rate=2e-12, sheath_rates=[2e-12, 2e-12], level=level - 1, steps=160 * level)
    if result["width"] is None:
        raise ValueError("Missing detector events.")
    mesh = result["mesh"]
    axes = [np.unique(axis) for axis in mesh.points.T]
    velocity = np.empty((*map(len, axes), 3))
    velocity[tuple(np.searchsorted(a, p) for a, p in zip(axes, mesh.points.T))] = result["flow"].velocity

    # Reconstruct the six-tetrahedron Cartesian split by sorting local fractions.
    # Integrate all 27 paths in x instead of advancing the engine's particle clock.
    def rhs(x, state):
        locations = state.reshape(-1, 3).copy()
        locations[:, 0] = x
        cell = np.column_stack([np.clip(np.searchsorted(a, p) - 1, 0, len(a) - 2) for a, p in zip(axes, locations.T)])
        fraction = np.column_stack([(p - a[i]) / (a[i + 1] - a[i]) for a, p, i in zip(axes, locations.T, cell.T)])
        if np.any((fraction < -1e-8) | (fraction > 1 + 1e-8)):
            raise ValueError("A reference particle left the channel.")
        order = np.argsort(-fraction, axis=1)
        speed = velocity[tuple(cell.T)].copy()
        for axis in order.T:
            previous = velocity[tuple(cell.T)]
            cell[np.arange(len(cell)), axis] += 1
            speed += (velocity[tuple(cell.T)] - previous) * fraction[np.arange(len(cell)), axis, None]
        if speed[:, 0].min() <= 0:
            raise ValueError("Reference requires forward flow.")
        axial = speed[:, 0].copy()
        speed[:, 0] = 1.0
        return (speed / axial[:, None]).ravel()

    initial = result["paths"]["positions"][0].copy()
    initial[:, 0] = 0
    path = solve_ivp(
        rhs,
        (4e-6, 225e-6),
        initial.ravel(),
        atol=np.tile([1e-10, 1e-13, 1e-13], len(initial)),
        rtol=1e-7,
        max_step=2e-6,
    )
    if not path.success:
        raise ValueError(path.message)
    final = path.y[:, -1].reshape(-1, 3)
    if capture is not None:
        capture.update(
            label="Sample span across 27 tracers (µm)",
            axis="Axial position (µm)",
            x=path.t * 1e6,
            y=np.ptp(path.y[1::3], axis=0) * 1e6,
        )
    return [result["outlet"], result["width"], np.mean(result["events"]["time"])], [
        6e-12,
        np.ptp(final[:, 1]),
        final[:, 0].mean(),
    ]


def cooling(*, level, capture=None):
    """Compare chip-to-inlet temperature rise, coolant flow and stack resistance."""
    from OptiFEM.contact import solve_contact

    with fem.CAD() as cad:
        chip = cad.occ.addBox(0, 0, 0, 4000, 4000, 500)
        plate = cad.occ.addBox(0, 0, 500, 4000, 4000, 1000)
        stack = cad.mesh(regions={"silicon": [chip], "copper": [plate]}, spacing=800 / level)
    contact = solve_contact(
        space=stack, physics="thermal", properties=[130.0, 390.0], interfaces={(0, 1): 2e-5}, axis=2, load=1.0
    )
    resistance = 1 / abs(contact["reaction"])
    # The fully developed momentum equation is scalar Poisson with dynamic viscosity.
    width, height = 1e-3, 0.5e-3
    duct = fem.rectangle_mesh(size=(width, height), shape=(16 * level, 8 * level))
    momentum = fem.ThermalSolver(mesh=duct, conductivity=0.001)
    for wall in ("x_min", "x_max", "y_min", "y_max"):
        momentum.set_temperature(boundary=wall, temperature=0.0)
    momentum.add_heat_source(power_density=5000.0)
    solution = momentum.solve()
    flow = solution.cell_values @ duct.measures
    odd = np.arange(1, 402, 2)
    exact_flow = (
        width
        * height**3
        * 5000
        / (12 * 0.001)
        * (1 - 192 * height / (np.pi**5 * width) * np.sum(np.tanh(odd * np.pi * width / (2 * height)) / odd**5))
    )
    area = 0.004**2
    exact_resistance = (0.0005 / 130 + 0.001 / 390 + 2e-5) / area
    # Mean wall temperature with uniform heat input into four identical parallel passages.
    rise = 0.8 * (resistance + 1 / (6000 * area) + 1 / (8 * 1000 * 4180 * flow))
    target = 0.8 * (exact_resistance + 1 / (6000 * area) + 1 / (8 * 1000 * 4180 * exact_flow))
    if capture is not None:
        mid = duct.points[:, 1] == height / 2
        order = np.argsort(duct.points[mid, 0])
        capture.update(
            label="Mid-height coolant speed (m/s)",
            axis="Channel width (mm)",
            x=duct.points[mid, 0][order] * 1e3,
            y=solution.values[mid][order],
        )
    return [rise, flow, resistance], [target, exact_flow, exact_resistance]


def vector_reference(*, n, side, wavelength, centers, radii, indices, samples=1):
    """Compute PEC guide indices with staggered transverse H differences on an n by n grid.

    Normal H vanishes at the walls. Divergence lives at cell centers and
    axial curl on interior corners. Material sampling is independent of FEM labels.
    """
    step = side / n
    nodes = np.linspace(-side / 2, side / 2, n + 1)
    middle = (nodes[1:] + nodes[:-1]) / 2

    def epsilon(x, y):
        grid = np.stack(np.meshgrid(x, y), axis=-1).reshape(-1, 2)
        values = np.full(len(grid), indices[0] ** 2)
        for center, radius, index in zip(centers, radii, indices[1:]):
            if samples == 1:
                values[np.sum(((grid - center) / radius) ** 2, axis=1) < 1] = index**2
                continue
            # Average epsilon over the staggered control square before forming its reciprocal.
            band = np.all(abs(grid - center) < radius + step, axis=1)
            where = grid[band] - center
            offsets = ((np.arange(samples) + 0.5) / samples - 0.5) * step
            fill = np.mean(
                ((where[:, 0, None, None] + offsets) / radius[0]) ** 2
                + ((where[:, 1, None, None] + offsets[:, None]) / radius[1]) ** 2
                < 1,
                axis=(1, 2),
            )
            values[band] += fill * (index**2 - indices[0] ** 2)
        return values

    edge = np.r_[epsilon(nodes[1:-1], middle), epsilon(middle, nodes[1:-1])]
    corner = epsilon(nodes[1:-1], nodes[1:-1])
    difference = sparse.diags([-1.0, 1.0], [0, 1], shape=(n - 1, n)) / step
    divergence = sparse.hstack([-sparse.kron(sparse.eye(n), difference.T), -sparse.kron(difference.T, sparse.eye(n))])
    curl = sparse.hstack([-sparse.kron(difference, sparse.eye(n - 1)), sparse.kron(sparse.eye(n - 1), difference)])
    k = 2 * np.pi / wavelength
    operator = (
        sparse.diags(edge) @ (sparse.eye(len(edge)) - curl.T @ sparse.diags(1 / corner) @ curl / k**2)
        - divergence.T @ divergence / k**2
    )
    values = eigs(
        operator.tocsc(),
        k=2,
        sigma=indices.max() ** 2,
        v0=np.random.default_rng(42).normal(size=len(edge)),
        return_eigenvectors=False,
        tol=1e-9,
    )
    if abs(values.imag).max() > 1e-8 or values.real.min() <= 0:
        raise ValueError("Expected two propagating lossless modes.")
    return np.sqrt(np.sort(values.real)[::-1])


def fiber(*, level, capture=None, splitting=False):
    """Compare the two largest vector modal index excesses above the host."""
    refinement = level / (72 if splitting else 36)
    side, wavelength = 12e-6, 1.55e-6
    centers = np.array([[0, 0], [3.3, 0], [-3.3, 0], [0, 2.7], [0, -2.7]]) * 1e-6
    radii = np.array([[2, 1.55], [0.62, 1.1], [0.62, 1.1], [1, 0.55], [1, 0.55]]) * 1e-6
    indices = np.array([1.44, 1.49, 1.4, 1.4, 1.4, 1.4])
    mesh = fem.inclusion_mesh(
        size=[side, side],
        centers=centers,
        radii=radii,
        spacing=1.1e-6 / refinement,
        targets=np.full(5, 0.42e-6 / refinement),
        **({"curved": True} if splitting else {}),
    )
    modes = fem.solve_vector_modes(
        space=mesh,
        wavelength=wavelength,
        refractive_index=indices[mesh.cell_labels],
        target_index=1.49,
        count=2,
        rtol=1e-10 if splitting else 1e-9,
        order=2 if splitting else 1,
    )
    if np.max(modes.residuals) > 1e-7:
        raise ValueError("Unconverged vector modes.")
    values = np.sort(modes.effective_indices.real)[::-1]
    reference = vector_reference(
        n=level,
        samples=12 if splitting else 1,
        side=side,
        wavelength=wavelength,
        centers=centers,
        radii=radii,
        indices=indices,
    )
    if capture is not None:
        capture.update(
            points=mesh.points - mesh.points.min(axis=0),
            cells=mesh.cells[:, :3],
            field=np.sum(abs(modes.electric[:, :, np.argmax(modes.effective_indices.real)]) ** 2, axis=1),
            unit="V²/m²",
        )
    if splitting:
        cubic = fem.solve_vector_modes(
            space=mesh,
            wavelength=wavelength,
            refractive_index=indices[mesh.cell_labels],
            target_index=1.49,
            count=2,
            rtol=1e-10,
            order=3,
        )
        if np.max(cubic.residuals) > 1e-7:
            raise ValueError("Unconverged cubic modes.")
        return [modes.birefringence, cubic.birefringence], [reference[0] - reference[1]] * 2
    return values - 1.44, reference - 1.44


STUDIES = {"F01": cavity, "F02": ring, "F03": cytometer, "F04": cooling, "F05": fiber}
