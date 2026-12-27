# Mixed-element conduction

Run `python -m tools.hybrid_study` with engine 75e2c1a or later.
The archived CPU double-precision solves use a relative CG tolerance of
1e-12. The reference equations use SI units.

| Intervals n | Annulus quads | Conductance error | Mixed volume cells | Maximum nodal temperature error |
|---:|---:|---:|---:|---:|
|4|64|1.588%|176|0.00850 K|
|8|256|0.393%|1,088|0.00218 K|
|16|1,024|0.098%|7,424|0.00055 K|

The conducting annulus has inner radius 1 m, outer radius 2 m and
conductivity 1 S/m. With 1 V applied, compare the outer reaction per
unit depth to 2π / ln(2) A/m. Both chord error and radial interpolation
contribute to the difference. There are 4n angular sectors.

A unit cube has insulated sides, zero end temperatures, conductivity
1 W/(m K) and heating 2 W/m³. The exact temperature rise is z(1−z) K
with z in metres. Interval n/2 (zero-based) joins hexes to prisms via
pyramids and tetrahedra. Each end extracted 1 W within 1e-10 W on all
grids. The temperature error includes internal pyramid apex nodes.
These two studies test scalar diffusion on generated meshes only.
