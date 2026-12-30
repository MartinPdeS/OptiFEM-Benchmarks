"""Accuracy studies of small optical differences with independent observables."""

import numpy as np
import OptiFEM as fem
from .flagships import fiber
from scipy.optimize import brentq, root
from scipy.special import jv, yv


def evaluate_precision(*, code, level, capture=None):
    """Return predictions and independent reference targets in SI units."""
    wave = 1.55e-6
    if code == "P01":
        return fiber(level=level, capture=capture, splitting=True)
    if code == "P02":
        guide = fem.Waveguide(size=(3.2e-6, 100e-9), background=3.48)
        for side in (-1, 1):
            guide.add_rectangle(name=str(side), width=200e-9, height=100e-9, position=(side * 300e-9, 0), material=1.44)
        solution = guide.solve(
            wavelength=wave, target_index=3.2, order=2, resolution=2 * level, pml_thickness=(0.8e-6, 0), pml_strength=4
        )

        def outgoing(pair):
            index = complex(*pair)
            k = 2 * np.pi / wave
            q, p = np.sqrt(np.array([3.48, 1.44]) ** 2 - index**2)
            a, b = k * 200e-9 * np.array([q, p])
            field = np.cos(a) * np.cos(b) - q * np.sin(a) * np.sin(b) / p
            derivative = -p * np.cos(a) * np.sin(b) - q * np.sin(a) * np.cos(b)
            residual = derivative - 1j * q * field
            return [residual.real, residual.imag]

        pole = root(outgoing, [3.2, 0.002], tol=1e-12)
        if not pole.success or np.linalg.norm(pole.fun) > 1e-9 or pole.x[1] <= 0:
            raise RuntimeError("Outgoing root unresolved")
        return solution.loss_db_per_m[0], 20 * np.log10(np.e) * 2 * np.pi / wave * pole.x[1]
    if code == "P03":
        width = 2e-6
        grid = wave + np.arange(-2, 3) * 40e-9 / level
        index = np.sqrt(1 - (grid / (2 * width)) ** 2)
        velocity = fem.dispersion(wavelengths=grid, effective_indices=index)[0][2]
        dispersion = fem.chromatic_dispersion(wavelengths=grid, effective_indices=index)[2]
        return [velocity, dispersion], [299792458 * index[2], wave / (299792458 * (2 * width) ** 2 * index[2] ** 3)]
    if code == "P05":
        mesh = fem.rectangle_mesh(size=(2e-6, 2e-6), shape=(level, level))
        pair = fem.solve_vector_modes(
            space=mesh,
            wavelength=wave,
            target_index=1.45,
            permittivity=np.array([1.5, 1.51, 1.5]) ** 2,
            order=3,
            count=2,
        )
        phase = 2 * np.pi * 100e-6 / wave
        exact = np.sqrt(np.array([1.5, 1.51]) ** 2 - (wave / 4e-6) ** 2)
        return phase * pair.birefringence, phase * (exact[1] - exact[0])
    if code == "P06":
        k = 2 * np.pi / wave
        inner, outer = k * 2e-6, k * 4e-6

        def determinant(order):
            """Require vanishing longitudinal-wall tangential field at both radii."""
            return jv(order, inner) * yv(order, outer) - yv(order, inner) * jv(order, outer)

        reference = brentq(determinant, 0.9 * 3e-6 * k, 1.05 * 3e-6 * k) / (3e-6 * k)
        guide = fem.Waveguide(size=(2e-6, 1e-6), background=1, resolution=level)
        modes = guide.solve(wavelength=wave, target_index=0.96, order=2, bend_radius=3e-6)
        return modes.effective_indices[0].real, reference
    if code == "P09":
        # Slab faces lie at 3/8 and 5/8 of the domain length.
        axial = 8 * ((12 * level + 7) // 8)
        mesh = fem.box_mesh(size=(3e-7, 2.5e-7, 1e-6), shape=(level + 1, level + 1, axial + 1))
        z = mesh.points[mesh.cells, 2].mean(axis=1)
        result = fem.solve_maxwell_3d(
            mesh=mesh, wavelength=1e-6, solver="direct", permittivity=np.where(abs(z - 0.5e-6) < 0.125e-6, 2.25, 1.0)
        )
        rho = -0.2
        phase = np.exp(2j * np.pi * 1.5 / 4)
        return abs(result.s11) ** 2, abs(rho * (1 - phase**2) / (1 - rho**2 * phase**2)) ** 2
    if code in ("P07", "P08", "P10"):
        mesh = fem.rectangle_mesh(size=(2e-6, 1e-6), shape=(2 * level, level))
        index = 1 + 0.001j if code == "P07" else 1
        wavelength = 3.96e-6 if code == "P10" else wave
        reference = np.sqrt(index**2 - (wavelength / 4e-6) ** 2)
        modes = fem.solve_vector_modes(
            space=mesh,
            wavelength=wavelength,
            refractive_index=index,
            order=2,
            target_index=0.14 if code == "P10" else 0.92,
        )
        if code == "P08":
            return modes.effective_area[0], 4e-12 / 3
        if code == "P07":
            return modes.loss_db_per_m[0], 20 * np.log10(np.e) * 2 * np.pi / wavelength * reference.imag
        return modes.effective_indices[0].real, reference
    if code != "P04":
        raise ValueError("Unknown optical benchmark")
    ring = fem.Microring()
    analytic = ring.study(power=0, sectors=16)
    width = analytic["linewidth"]
    center = ring.group / (
        round(2 * np.pi * ring.radius * ring.index / ring.reference) / (2 * np.pi * ring.radius)
        - (ring.index - ring.group) / ring.reference
    )
    offset = np.linspace(-250e-12, 250e-12, level + 1)
    power = abs(ring.transfer(wavelengths=center + offset)) ** 2
    mid = level // 2
    half = (1 + power[mid]) / 2
    if min(power[0], power[-1]) <= half:
        raise ValueError("Missing resonance shoulders")
    observed = np.interp(half, power[mid:], offset[mid:]) - np.interp(half, power[mid::-1], offset[mid::-1])
    if capture is not None:
        capture.update(label="Through power", axis="Detuning (pm)", x=offset * 1e12, y=power)
    return observed, width
