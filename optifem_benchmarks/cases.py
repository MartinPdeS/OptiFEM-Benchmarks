"""Small deterministic OptiFEM studies in SI units, adapted from the MIT engine verification suite."""

import json
import numpy as np
import OptiFEM as fem
from .comparisons import compare
from .studies import SECTIONS, coupled
from dataclasses import dataclass
from math import acos, exp, hypot, pi, sinh, sqrt, tanh
from pathlib import Path


@dataclass(frozen=True)
class Case:
    """Describe the reported observable, relative tolerance and refinement schedule."""

    title: str
    unit: str
    reference: float | tuple | None
    limit: float
    method: str
    levels: tuple = (8, 12, 16, 20, 24, 28, 32)
    axis: str = "grid resolution"
    trend: bool = False
    source: str = ""


CATEGORIES = {
    "B": "Experimental",
    "F": "Engineering",
    "P": "Precision photonics",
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
        (4, 5, 6, 8, 9, 10, 12),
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
        (3, 4, 5, 6, 7),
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
        (3, 4, 5, 6, 7, 8, 9),
        "transverse resolution",
        True,
    ),
    "A18": Case(
        "PEC cavity resonance",
        "Hz",
        (299792458 * hypot(1, 1 / 0.8) / (2 * (1.5 + 0.01j) ** 0.5)).real,
        0.012,
        "Real part of the rectangular cavity (1,1,0) resonance at εr = 1.5 + 0.01i.",
        (3, 4, 5, 6, 7),
    ),
    "A19": Case(
        "Vacuum Bloch dispersion",
        "Hz",
        299792458 * hypot(0.5, 1, -0.4) / (2 * pi),
        0.006,
        "Larger absolute frequency deviation of two transverse polarizations at k = (0.5,1,−0.4) rad/m.",
        (3, 4, 5, 6, 7),
    ),
    "A20": Case(
        "Optical diffusion · exit fluence",
        "W/m²",
        1 / sinh(1),
        0.002,
        "Unit length, D = 1 m and absorption 1/m. Unit inward flux at entrance, reflecting elsewhere. Solution cosh(1−z)/sinh(1).",
        (4, 6, 8, 10, 12, 14, 16),
        "axial intervals",
        True,
    ),
    "C01": Case(
        "STEP · bored two-part conductor",
        "W",
        (1 - pi * 0.2**2) * 1e-3 / 1.5,
        0.008,
        "Two 1 mm cubes in series with a 0.2 mm radius offset through bore. Conductivities 1 and 2 S/m. Compare power at 1 V to V²/R using net area. Known failure in OptiFEM 0.29.0: assembly_mesh rejects bore terminal area at spacing 0.25 mm. This study selects x extrema instead.",
        (4, 6, 8, 10, 12, 14, 16),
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
        (4, 5, 6, 7, 8),
    ),
    "X01": Case(
        "Fiber LP01 · PyFiberModes",
        "1",
        None,
        5e-8,
        "SMF28 at 1550 nm. Match core radius and indices, compare effective index. OptiFEM truncates the cladding at 8 core radii.",
        (4, 5, 6, 7, 8),
        "core resolution",
    ),
    "E02": Case(
        "Acoustic tube · measured peak",
        "Hz",
        1698,
        0.015,
        "Rigid 0.61 m tube. Target the sixth axial mode from geometry, compare to 1698 Hz (2 Hz resolution). Numerical limit 1681.97 Hz at c = 342 m/s.",
        (48, 64, 80, 96, 128, 160, 192),
        "axial intervals",
        False,
        TUBE_SOURCE,
    ),
}


for code, (title, area) in SECTIONS.items():
    resistance = (1.5 + (0.25 if code == "C10" else 0)) / area * 1e3
    CASES[code] = Case(
        "STEP · " + title,
        "W",
        1 / resistance,
        0.008,
        "Prismatic sections in series, each 1 mm long at 1, 2 and (if present) 4 S/m. Bias 1 V. Net area "
        + f"{area:.8g} mm². Insulated sides. Synthetic STEP import.",
        (4, 5, 6, 7, 8),
        "intervals/mm",
    )
SPECTRA = json.loads(Path(__file__).with_name("spectra.json").read_text())
for index, record in enumerate(SPECTRA, 3):
    CASES[f"E{index:02}"] = Case(
        record["material"].replace("/", " · "),
        "complex index",
        None,
        0.1,
        "Visible-band tabulated optical constants. Hold out the centre row of nine consecutive samples near 600 nm. Interpolate n + ik between the two endpoints. Start four rows away on each side and move one endpoint inward per level, starting on the short-wavelength side. A 10% screening threshold on the complex index does not establish accuracy of weak absorption.",
        (1, 2, 3, 4, 5, 6, 7),
        "bracket refinement step",
        False,
        record["source"],
    )
CASES.update(
    {
        "M03": Case(
            "Thermal expansion",
            "m",
            1e-6,
            1e-6,
            "10 mm bar at 300–320 K. Integrate axial strain αΔT with α = 10⁻⁵/K and ν = 0.",
            (4, 5, 6, 7, 8),
        ),
        "M04": Case(
            "Heated ring shift",
            "m",
            None,
            0.004,
            "Compare computed wavelength shift to annular thermal resistance and local group dispersion at 100 µW. Both estimates use the same cold resonance.",
            (24, 32, 40, 48, 64, 80, 96),
            "sectors",
            True,
        ),
        "M05": Case(
            "Thermo-optic switch",
            "1",
            None,
            0.005,
            "Uniform heating of an insulated-sided slab. Use its mean rise in the balanced switch law sin²(π Δn L/λ), L = 100 µm.",
            trend=True,
        ),
        "M06": Case(
            "Shear-flow tracer",
            "m",
            0.5,
            1e-6,
            "Solve Couette flow and integrate dx/dt = y from (0.1, 0.4) for one second.",
            (4, 5, 6, 8, 9, 10, 12),
        ),
        "M07": Case(
            "Gravitational settling",
            "m",
            None,
            1e-8,
            "100 µm sphere at 1200 kg/m³ in still water. Integrate Stokes drag with buoyancy for 0.1 s.",
        ),
        "M08": Case(
            "Acoustic radiation force density",
            "N/m³",
            None,
            1e-8,
            "Integrate −∇(χ|p|²/4ρc²) for p = 10⁵x Pa and contrast 0.5. Prescribed pressure.",
        ),
        "M09": Case(
            "Dielectrophoretic force density",
            "N/m³",
            3e-9,
            1e-6,
            "Recover the mean dipole force density in the central half of the unit square at prescribed RMS voltage x².",
        ),
        "M10": Case(
            "Electrostatic carrier balance",
            "m⁻¹",
            exp(1) - 1,
            0.001,
            "Solve a 25 mV potential drop then electron equilibrium. Integrate exp(x) over the unit square.",
            trend=True,
        ),
    }
)

CASES.update(
    {
        "X02": Case(
            "Sphere · PyMieSim",
            "m²",
            None,
            0.07,
            "Scattering and absorption cross sections of an isolated radius 200 nm sphere at 1 µm, n = 1.2 + 0.01i. Volume discretization versus Mie series.",
            (5, 6, 7, 8, 9),
            "global intervals",
        ),
        "X03": Case(
            "Robin slab · MomentRT",
            "W/m²",
            None,
            1e-8,
            "Mean nodal fluence under 1 mW on a 2 × 2 × 4 mm slab. Matched P1 diffusion assumptions and grid. Shared methods limit independence.",
            (2, 3, 4, 5, 6, 7, 8),
        ),
        "X04": Case(
            "Tetrahedron volume · Gmsh",
            "m³",
            1.0,
            1e-9,
            "Compare integrated mesh volume of independent structured and unstructured unit cubes. A geometric invariant only.",
            (3, 4, 5, 6, 7, 8),
        ),
        "X05": Case(
            "Convective heater · SciPy BVP",
            "K",
            None,
            0.002,
            "Mean temperature rise with k = 2, h = 4, q = 12. Compare triangular FEM with adaptive 1D collocation.",
            trend=True,
        ),
        "X06": Case(
            "Bimolecular decay · SciPy",
            "1",
            None,
            0.001,
            "Trapezoidal reaction diffusion versus DOP853 for u′ = −u²/2 with uniform initial u = 1 at 2 s.",
            axis="time steps",
            trend=True,
        ),
        "X07": Case(
            "Vortex trajectory · SciPy",
            "m",
            None,
            0.002,
            "Compare position at 2 s to DOP853 for solid-body rotation around (0.5, 0.5).",
            (16, 24, 32, 40, 48, 56, 64),
            "time steps",
            True,
        ),
        "X08": Case(
            "MEMS equilibrium · SciPy",
            "m",
            None,
            1e-8,
            "Stable displacement at 4 V and 2 µm gap. Brent root versus reduced parallel-plate model.",
            (1,),
            "reduced model",
        ),
        "X09": Case(
            "Acoustic cavity · SciPy",
            "Hz",
            None,
            0.002,
            "Third axial mode of a 1 m tube at 340 m/s. Compare tetrahedra to 2048-cell finite differences.",
            (24, 32, 40, 48, 64, 80, 96),
            "intervals",
            True,
        ),
        "X10": Case(
            "Rectangular duct · SciPy",
            "m³/s",
            None,
            0.005,
            "Flow through a 2 × 1 m section with unit viscosity and pressure gradient. Compare with a sparse 256 × 128 finite difference grid.",
            trend=True,
        ),
    }
)


CASES.update(
    {
        "F01": Case(
            "Photonic crystal cavity",
            "m",
            None,
            0.003,
            "Defect wavelength in a lossless, closed 1D Bragg stack. Each quarter-wave pair maps an electric node to a node. The central half-wave layer sets the 1550 nm reference. No radiation Q.",
            (1, 2, 3, 4, 5),
            "level · 4L slices per mirror layer",
            True,
        ),
        "F02": Case(
            "Thermally tuned microring",
            "K, m",
            None,
            0.01,
            "Core rise and resonance shift. Iterate optical absorption against a 3D conduction solve. Compare with exact axial resistance and a bracketed power balance on the blue-detuned branch. Single optical mode and insulated sides.",
            (1, 2, 3, 4, 5),
            "level · 16L angular sectors",
            True,
        ),
        "F03": Case(
            "Hydrodynamically focused flow cytometer",
            "m³/s, m, s",
            None,
            0.02,
            "Outlet rate, detector span and mean arrival time for 27 passive tracers. Check imposed flux and integrate in axial distance with SciPy RK45 on the same velocity field. This tests tracking and conservation. Flow accuracy requires a separate CFD reference.",
            (1, 2, 3),
            "level · 160L time steps",
        ),
        "F04": Case(
            "Liquid-cooled electronic assembly",
            "K, m³/s, K/W",
            None,
            0.01,
            "Chip rise above inlet, flow per passage and stack resistance. Compare two CAD solids in thermal contact and fully developed channel momentum with series conduction and a rectangular duct Fourier solution. Mean coolant balance with prescribed film coefficient. No local conjugate CFD.",
            (1, 2, 3, 4, 5),
            "level · 16L × 8L duct intervals",
            True,
        ),
        "F05": Case(
            "Optical fiber with complex inclusions",
            "dimensionless",
            None,
            0.05,
            "First two effective indices minus 1.44 at 1550 nm. Compare fitted vector FEM with staggered transverse magnetic finite differences on an independently sampled Cartesian grid. Five elliptical inclusions and a closed PEC box. The limit applies to index excess, not polarization splitting.",
            (36, 54, 72, 90, 108),
            "reference intervals per side",
        ),
    }
)


CASES.update(
    {
        "F06": Case(
            "Dissimilar busbar joint",
            "A",
            None,
            1e-6,
            "1 mV bias, 200 µm square contact. Compare measured reaction current to the sum of two bulk resistances and 1e-10 Ω m² interface resistivity. Uniform normal loading gives a patch test.",
            (1, 2, 3, 4, 5),
            "refinement",
        ),
        "F07": Case(
            "Frictionless compression pad",
            "N",
            None,
            2e-4,
            "100 nm imposed closure of a 100 and 200 µm bilayer with zero Poisson ratios. Compare reaction to two axial springs in series under full contact.",
            (1, 2, 3, 4, 5),
            "refinement",
        ),
        "F08": Case(
            "Transient thermal grating",
            "K",
            None,
            0.002,
            "Insulated 1 mm strip with a 10 K half-cosine perturbation. Compare its amplitude at 100 ms against the diffusion eigenfunction. Refine space and time together.",
            (1, 2, 3, 4, 5),
            "refinement",
            True,
        ),
        "F09": Case(
            "Closed acoustic calibration cell",
            "pressure ratio",
            None,
            0.001,
            "Normalized end amplitude of a lossless 1 m rigid duct at 50 Hz against the standing-wave solution at 340 m/s.",
            (1, 2, 3, 4, 5),
            "refinement",
            True,
        ),
        "F10": Case(
            "Film heater on a convective sink",
            "K",
            None,
            0.001,
            "Mean rise over a 20 × 2 µm film at 1 V. Compare Joule heat transfer against a parabolic temperature profile and a 100 kW/(m² K) surface conductance.",
            (1, 2, 3, 4, 5),
            "refinement",
            True,
        ),
        "P05": Case(
            "Biaxial guide phase retardation",
            "rad",
            None,
            1e-5,
            "Cubic vector modes in a 2 µm square conducting guide with principal indices 1.50 and 1.51. Compare the accumulated phase difference over 100 µm with TE cutoff theory.",
            (4, 5, 6, 7, 8),
            "intervals",
        ),
        "P06": Case(
            "Annular bend propagation",
            "index",
            None,
            1e-7,
            "Conducting bend with inner and outer radii of 2 and 4 µm. Solve the independent cylindrical Bessel determinant for the angular propagation constant.",
            (8, 12, 16, 20, 24, 28, 32),
            "resolution",
            True,
        ),
        "P07": Case(
            "Absorbing waveguide",
            "dB/m",
            None,
            1e-5,
            "Homogeneous index 1 + 0.001i. Compare attenuation to the complex TE10 dispersion relation with no absorbing boundary.",
            (3, 4, 5, 6, 8, 10, 12),
            "short-axis intervals",
        ),
        "P08": Case(
            "Effective area of a confined mode",
            "m²",
            None,
            1e-4,
            "Integrate the normalized intensity moments of TE10 and compare with two thirds of the conducting guide area.",
            (3, 4, 5, 6, 8, 10, 12),
            "short-axis intervals",
        ),
        "P09": Case(
            "Dielectric etalon reflection",
            "power fraction",
            None,
            0.02,
            "TEM incidence on a 250 nm dielectric slab at 1 µm. Compare 3D port reflectance to two-interface interference. Use twelve axial intervals per transverse interval, rounding up to a multiple of eight to fit both interfaces. The slab is centered and has index 1.5.",
            (4, 5, 6, 7, 8),
            "transverse intervals",
            True,
        ),
        "P10": Case(
            "Near-cutoff propagation",
            "index",
            None,
            0.001,
            "The vacuum TE10 operating wavelength is 99% of cutoff. Check the small propagating index against the analytic dispersion relation.",
            (3, 4, 5, 6, 8, 10, 12),
            "short-axis intervals",
            True,
        ),
        "P01": Case(
            "Polarization splitting · inclusion fiber",
            "Δn",
            None,
            0.03,
            "F05 geometry. Second- and third-order edge fields (in that order) on the same curved interfaces versus a staggered magnetic grid with 12 × 12 subcell permittivity samples. Both discretizations vary. Compare the real index gap, not the two absolute indices.",
            (72, 108, 144, 180, 216),
            "reference intervals per side",
        ),
        "P02": Case(
            "Confinement loss · leaky slab",
            "dB/m",
            None,
            0.003,
            "Even TE outgoing pole in a 400 nm high-index core between two 200 nm barriers. Compare second-order vector FEM with finite absorbing layers against the analytic transfer condition. Power loss convention.",
            (20, 24, 28, 32, 36, 40, 48),
            "physical subdivisions",
        ),
        "P03": Case(
            "Waveguide dispersion · TE10",
            "m/s, s/m²",
            None,
            1e-5,
            "Group velocity and chromatic dispersion at 1550 nm from five samples of a closed, empty 2 µm guide. Exact cutoff dispersion isolates differentiation from mesh error.",
            (1, 2, 3, 4, 5, 6, 7),
            "level · step 40/L nm",
            True,
        ),
        "P04": Case(
            "Resonance linewidth · all-pass ring",
            "m",
            None,
            0.002,
            "Half-depth linewidth from sampled through power with interpolated crossings versus the analytic ring formula. Linear phase dispersion, zero heating and no background fit.",
            (16, 24, 32, 40, 48, 56, 64),
            "intervals across 500 pm",
        ),
    }
)


CASES["B01"] = Case(
    "Partitioned cavity · five measured resonances",
    "Hz",
    (570.0, 1470.0, 1534.0, 1555.0, 1840.0),
    0.05,
    "Petyt measurements reproduced by Chen & Chen, Table 3. Rigid 236 × 113 mm cavity with a half-height central partition. K = 118300 Pa, density 1 kg/m³. Compare sorted nonzero modes. The 5% screening limit applies to every frequency.",
    (12, 24, 48, 96, 192),
    "intervals across height",
    False,
    "https://msvlab.ntou.edu.tw/paper/eabe/eabe-01.pdf",
)
CASES["X11"] = Case(
    "Partitioned cavity · dual boundary elements",
    "Hz",
    (584.0, 1439.0, 1518.0, 1537.0, 1818.0),
    0.04,
    "Same geometry as B01. Compare against the published UT + LM dual boundary element frequencies in Table 3, independent of the experimental pass criterion.",
    (12, 24, 48, 96, 192),
    "intervals across height",
    False,
    "https://msvlab.ntou.edu.tw/paper/eabe/eabe-01.pdf",
)


def evaluate(*, code, level, capture=None):
    """Return one observable and its independent target in the case units."""
    if code in ("B01", "X11"):
        from .partition import partition_modes

        return partition_modes(n=level, capture=capture), CASES[code].reference
    if code.startswith("F") and code >= "F06":
        from .devices import evaluate_device

        return evaluate_device(code=code, level=level, capture=capture)
    if code.startswith("P"):
        from .precision import evaluate_precision

        return evaluate_precision(code=code, level=level, capture=capture)
    if code.startswith("F"):
        from .flagships import STUDIES

        if level not in CASES[code].levels:
            raise ValueError("Choose a declared engineering level for this case.")
        return STUDIES[code](level=level, capture=capture)
    if code.startswith("X") and code != "X01":
        return compare(code=code, n=level)
    if code.startswith("M") and code >= "M03":
        return coupled(code=code, n=level)
    if code.startswith("E") and code >= "E03":
        rows = np.array(SPECTRA[int(code[1:]) - 3]["rows"])
        center = np.clip(np.argmin(abs(rows[:, 0] - 0.6)), 4, len(rows) - 5)
        bounds = rows[[center - 4 + level // 2, center + 4 - (level - 1) // 2]]
        material = fem.Material.tabulated(wavelengths=bounds[:, 0] * 1e-6, indices=bounds[:, 1] + 1j * bounds[:, 2])
        return material(wavelength=rows[center, 0] * 1e-6), complex(*rows[center, 1:])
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
            if capture is not None:
                x = mesh.points[mesh.cells, 0].mean(axis=1)
                exact = 300 - 5 * x if code == "A01" else 300 + (4 if code == "A03" else 1) * x * (1 - x)
                capture.update(points=mesh.points, cells=mesh.cells, field=result.cell_values, exact=exact, unit="K")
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
        result = solver.solve()
        value = result.dissipated_power
        if capture is not None:
            x = mesh.points[mesh.cells, 0].mean(axis=1)
            capture.update(
                points=mesh.points,
                cells=mesh.cells,
                field=result.potential[mesh.cells].mean(axis=1),
                exact=1 - x if code == "A08" else x * (1 - x),
                unit="V",
            )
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
        velocity, value = fem.duct_flow(space=mesh, viscosity=2, pressure_drop_per_length=2)
        if capture is not None:
            x, y = mesh.points[mesh.cells].mean(axis=1).T
            exact = sum(
                4 / (i * pi) ** 3 * (1 - np.cosh(i * pi * (y - 0.5)) / np.cosh(i * pi / 2)) * np.sin(i * pi * x)
                for i in range(1, 100, 2)
            )
            capture.update(
                points=mesh.points, cells=mesh.cells, field=velocity[mesh.cells].mean(axis=1), exact=exact, unit="m/s"
            )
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
    elif code.startswith("C"):
        with fem.CAD(unit=1e-3) as cad:
            tags = cad.import_step(path=Path(__file__).with_name("bored.step" if code == "C01" else code + ".step"))
            parts = dict(
                zip(
                    ("left", "center", "right") if code == "C10" else ("left", "right"),
                    sorted(tags, key=lambda tag: cad.occ.getCenterOfMass(3, tag)[0]),
                    strict=True,
                )
            )
            mesh = cad.mesh(
                regions={name: [tag] for name, tag in parts.items()},
                spacing=1 / n,
                curvature=3 * n if code == "C01" else 4 * n,
            )
        facets = {"left": "x_min", "right": "x_max"}
        sigma = np.array([{"left": 1.0, "center": 4.0, "right": 2.0}[mesh.region_names[i]] for i in mesh.cell_labels])
        solver = fem.CurrentSolver(mesh=mesh, conductivity=sigma)
        solver.set_voltage(boundary=facets["left"], voltage=1)
        solver.set_voltage(boundary=facets["right"], voltage=0)
        result = solver.solve()
        value = result.dissipated_power
        if capture is not None:
            triangles = mesh.boundary_facets[mesh.face_indices(name="x_min")]
            used, cells = np.unique(triangles.ravel(), return_inverse=True)
            capture.update(points=mesh.points[used, 1:] * 1000, cells=cells.reshape(-1, 3), unit="mm")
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
