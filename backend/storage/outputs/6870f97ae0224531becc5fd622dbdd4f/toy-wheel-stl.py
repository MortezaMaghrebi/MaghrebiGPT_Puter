#!/usr/bin/env python3
"""
Generate a 3D-printable STL of a toy car wheel.

Dimensions : 30 mm diameter x 10 mm width (3 cm x 1 cm)
Axle hole  : 3 mm through hole for the axle
Output     : toy_wheel.stl  (ASCII STL, millimetre units, watertight)

No external libraries needed - pure Python 3.
Usage: python toy_wheel_stl.py
"""

import math

# ---------- Settings (all values in millimetres) ----------
DIAMETER  = 30.0   # outer diameter of the wheel (3 cm)
WIDTH     = 10.0   # width / thickness of the wheel (1 cm)
AXLE_HOLE = 3.0    # diameter of the through hole for the axle
SEGMENTS  = 72     # tessellation quality (higher = smoother)

OUT_FILE = "toy_wheel.stl"

# ---------- Derived values ----------
r_out = DIAMETER / 2.0
r_in  = AXLE_HOLE / 2.0
z_bot = -WIDTH / 2.0
z_top =  WIDTH / 2.0


def ring(radius, z, n):
    """n points around a circle at height z, counter-clockwise seen from +z."""
    return [
        (radius * math.cos(2.0 * math.pi * i / n),
         radius * math.sin(2.0 * math.pi * i / n),
         z)
        for i in range(n)
    ]


triangles = []


def add_quad(a, b, c, d):
    """Add a quad as two triangles with the given winding order."""
    triangles.append((a, b, c))
    triangles.append((a, c, d))


outer_b = ring(r_out, z_bot, SEGMENTS)
outer_t = ring(r_out, z_top, SEGMENTS)
inner_b = ring(r_in,  z_bot, SEGMENTS)
inner_t = ring(r_in,  z_top, SEGMENTS)

for i in range(SEGMENTS):
    j = (i + 1) % SEGMENTS
    add_quad(outer_b[i], outer_b[j], outer_t[j], outer_t[i])   # outer tyre wall
    add_quad(outer_t[i], outer_t[j], inner_t[j], inner_t[i])   # top face (annulus)
    add_quad(inner_b[i], inner_b[j], outer_b[j], outer_b[i])   # bottom face (annulus)
    add_quad(inner_t[i], inner_t[j], inner_b[j], inner_b[i])   # axle hole wall


def facet_normal(a, b, c):
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    length = math.sqrt(nx * nx + ny * ny + nz * nz)
    if length == 0.0:
        return (0.0, 0.0, 0.0)
    return (nx / length, ny / length, nz / length)


with open(OUT_FILE, "w", encoding="ascii") as f:
    f.write("solid toy_wheel\n")
    for a, b, c in triangles:
        n = facet_normal(a, b, c)
        f.write("  facet normal {:.6f} {:.6f} {:.6f}\n".format(*n))
        f.write("    outer loop\n")
        for v in (a, b, c):
            f.write("      vertex {:.6f} {:.6f} {:.6f}\n".format(*v))
        f.write("    endloop\n")
        f.write("  endfacet\n")
    f.write("endsolid toy_wheel\n")

print("Wrote {} ({} triangles, {:.1f} x {:.1f} x {:.1f} mm)".format(
    OUT_FILE, len(triangles), DIAMETER, DIAMETER, WIDTH))
