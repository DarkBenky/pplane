#!/usr/bin/env python3
"""Reference models of the KAVAN GO-17MG and GO-9MG micro servos.

Geometry is taken from KAVAN's dimension drawings (product gallery):

  GO-17MG  https://www.kavanrc.com/en/item/go-17mg-servo-17g-140705
            printed: 34 over the shaft, 29.75 boss top, 19.4 flange underside,
            2 flange thickness, 37.75 flange length, 28.5 case length at the
            flange, 13.5 flange width, 2x hole 3.5
  GO-9MG   https://www.kavanrc.com/en/item/go-9mg-0-11s-60-2-2kg-cm-144744
            printed: 29.6 shaft top, 26.4 boss top, 21.4 case top,
            17.1 flange underside, 2 flange thickness, 31.8 flange length,
            12.1 flange width, 2x slot 2.2 on 28 spacing (8.57 / 19.43 about
            the output shaft), shaft 5.0 [21T]

plus the KAVAN spec sheet (case 28.3 x 13.3 x 29.7 / 23 x 12.1 x 21.4) and
servodatabase.com for weight/torque/speed.

What the drawings do NOT print (scaled off the drawing render):

  GO-17MG  case shoulder height 26.4 (the flat top under the 29.75 boss) and the
           sloped top at the cable-far end (10.3 -> 22.6)
           boss cone 14.0 -> 12.6
           mounting slots 2x 3.5 on 34.0 centres (1.875 mm slot inset, the same
           slot style the 9MG drawing dimensions)
           output shaft 4.0 dia / 20 teeth (KAVAN lists no spline; the drawn
           shaft measures 3.7-4.0), horn screw 2.0
  GO-9MG   boss cone 14.8 -> 11.4, and the 4.0 dia moulded peg 5.8 behind the
           shaft (both scaled off the drawing), horn screw 2.2

Each STL is a closed solid of the complete servo (case, top bearing boss,
splined output shaft with its centre horn-screw hole, mounting flange with the
open-ended mounting slots, and a short cable stub).  The cable is a straight
6 mm stub used as a routing marker; set CABLE_LEN = 0 for a cable-free model.

Frame (both servos, orientation as installed):
    X   long axis, cable exits towards -X
    Y   width, centred on the case
    Z   up, case bottom = 0, output shaft points +Z
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import trimesh

BASE_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = BASE_DIR / "models" / "hardware"
OUT_DIR.mkdir(parents=True, exist_ok=True)

ENGINE = "manifold"

# Set to 0 to export the servos without the cable stubs.
CABLE_LEN = 6.0


# --------------------------------------------------------------------------
# mesh helpers
# --------------------------------------------------------------------------
def rounded_polygon(corners, radii, seg=14):
    """Closed CCW 2D outline of a polygon with rounded corners (arcs sampled)."""
    corners = np.asarray(corners, dtype=float)
    out = []
    for i, p in enumerate(corners):
        p_prev = corners[i - 1]
        p_next = corners[(i + 1) % len(corners)]
        r = float(radii[i])
        if r <= 0.0:
            out.append(p)
            continue
        u = p_prev - p
        u /= np.linalg.norm(u)
        v = p_next - p
        v /= np.linalg.norm(v)
        angle = np.arccos(np.clip(np.dot(u, v), -1.0, 1.0))
        if angle < 1e-6 or np.pi - angle < 1e-6:
            out.append(p)
            continue
        tangent = r / np.tan(angle / 2.0)
        t1 = p + u * tangent
        t2 = p + v * tangent
        centre = p + (u + v) / np.linalg.norm(u + v) * (r / np.sin(angle / 2.0))
        a1 = np.arctan2(t1[1] - centre[1], t1[0] - centre[0])
        a2 = np.arctan2(t2[1] - centre[1], t2[0] - centre[0])
        sweep = (a2 - a1 + np.pi) % (2.0 * np.pi) - np.pi
        for j in range(seg + 1):
            a = a1 + sweep * j / seg
            out.append(centre + r * np.array([np.cos(a), np.sin(a)]))
    return np.asarray(out, dtype=float)


def prism(points, z0, z1):
    """Extrude a closed 2D outline (star-shaped about its centroid) along +Z."""
    pts = np.asarray(points, dtype=float)
    centre = pts.mean(axis=0)
    verts = np.vstack([pts, centre])
    n = len(pts)
    faces = np.array([[n, i, (i + 1) % n] for i in range(n)], dtype=int)
    mesh = trimesh.creation.extrude_triangulation(verts, faces, float(z1 - z0))
    mesh.apply_translation([0.0, 0.0, float(z0)])
    mesh.process(validate=True)
    mesh.fix_normals()
    return mesh


def prism_xz(points_xz, y0, y1):
    """Extrude a closed 2D outline given in the XZ plane, centred between y0 and y1."""
    depth = y1 - y0
    mesh = prism(points_xz, 0.0, depth)
    mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2.0, [1, 0, 0]))
    # rotation maps the extrusion to y in [-depth, 0]
    mesh.apply_translation([0.0, depth / 2.0, 0.0])
    return mesh


def frustum(d_bottom, d_top, z0, z1, sections=96):
    """Truncated cone centred on the Z axis."""
    ang = np.linspace(0.0, 2.0 * np.pi, sections, endpoint=False)
    r0, r1 = d_bottom / 2.0, d_top / 2.0
    bottom = np.column_stack([r0 * np.cos(ang), r0 * np.sin(ang), np.full(sections, z0)])
    top = np.column_stack([r1 * np.cos(ang), r1 * np.sin(ang), np.full(sections, z1)])
    verts = np.vstack([bottom, top, [0.0, 0.0, z0], [0.0, 0.0, z1]])
    faces = []
    for i in range(sections):
        j = (i + 1) % sections
        faces.append([i, j, sections + j])
        faces.append([i, sections + j, sections + i])
        faces.append([2 * sections, j, i])
        faces.append([2 * sections + 1, sections + i, sections + j])
    mesh = trimesh.Trimesh(vertices=verts, faces=np.asarray(faces), process=True)
    mesh.fix_normals()
    if mesh.volume < 0.0:
        mesh.invert()
    return mesh


def spline_polygon(d_tip, d_root, teeth):
    """2D outline of a splined shaft (flat-topped teeth, straight flanks)."""
    rt, rr = d_tip / 2.0, d_root / 2.0
    period = 2.0 * np.pi / teeth
    pts = []
    for i in range(teeth):
        a = i * period
        pts.append((rt, a - 0.25 * period))
        pts.append((rt, a + 0.25 * period))
        pts.append((rr, a + 0.55 * period))
        pts.append((rr, a + 0.95 * period))
    return np.array([[r * np.cos(t), r * np.sin(t)] for r, t in pts])


def slot_cutter(x_center, plate_half_l, hole_d, z0, z1):
    """Open-ended mounting slot: hole circle + straight channel to the plate end."""
    r = hole_d / 2.0
    height = (z1 - z0) + 2.0
    mid_z = (z0 + z1) / 2.0
    circle = trimesh.creation.cylinder(radius=r, height=height, sections=48)
    circle.apply_translation([x_center, 0.0, mid_z])
    sign = 1.0 if x_center >= 0.0 else -1.0
    outer = plate_half_l + 0.5
    length = outer - abs(x_center)
    channel = trimesh.creation.box(extents=[length, hole_d, height])
    channel.apply_translation([sign * (abs(x_center) + length / 2.0), 0.0, mid_z])
    return trimesh.boolean.union([circle, channel], engine=ENGINE)


# --------------------------------------------------------------------------
# servo builders
# --------------------------------------------------------------------------
def build_servo(spec):
    case_l = spec["case_l"]
    case_w = spec["case_w"]
    case_top = spec["case_top"]
    half_l, half_w = case_l / 2.0, case_w / 2.0

    # case: plan outline x side silhouette
    plan = rounded_polygon(
        [(-half_l, -half_w), (half_l, -half_w), (half_l, half_w), (-half_l, half_w)],
        [spec["case_corner_r"]] * 4,
    )
    outline = [(-half_l, 0.0), (half_l, 0.0)]
    radii = [spec["bottom_r"], spec["bottom_r"]]
    if spec["top_chamfer"] is not None:
        chamfer_x, chamfer_z = spec["top_chamfer"]
        outline += [(half_l, chamfer_z), (chamfer_x, case_top), (-half_l, case_top)]
        radii += [spec["case_top_r"], spec["case_top_r"], spec["case_top_r"]]
    else:
        outline += [(half_l, case_top), (-half_l, case_top)]
        radii += [spec["case_top_r"], spec["case_top_r"]]
    body = trimesh.boolean.intersection(
        [
            prism(plan, -2.0, case_top + 5.0),
            prism_xz(rounded_polygon(outline, radii), -half_w - 2.0, half_w + 2.0),
        ],
        engine=ENGINE,
    )

    # mounting flange with the two open slots
    flange_l, flange_w = spec["flange_l"], spec["flange_w"]
    flange_z = spec["flange_z"]
    flange_top = flange_z + spec["flange_t"]
    plate = prism(
        rounded_polygon(
            [
                (-flange_l / 2.0, -flange_w / 2.0),
                (flange_l / 2.0, -flange_w / 2.0),
                (flange_l / 2.0, flange_w / 2.0),
                (-flange_l / 2.0, flange_w / 2.0),
            ],
            [spec["flange_r"]] * 4,
        ),
        flange_z,
        flange_top,
    )
    cutters = [
        slot_cutter(sign * spec["hole_x"], flange_l / 2.0, spec["hole_d"], flange_z, flange_top)
        for sign in (-1.0, 1.0)
    ]
    plate = trimesh.boolean.difference([plate] + cutters, engine=ENGINE)

    parts = [body, plate]

    # top bearing boss (cone clipped to the case footprint)
    boss_z0, boss_d0, boss_z1, boss_d1 = spec["boss"]
    boss = frustum(boss_d0, boss_d1, boss_z0, boss_z1)
    boss.apply_translation([spec["shaft_x"], 0.0, 0.0])
    boss = trimesh.boolean.intersection(
        [boss, prism(plan, boss_z0 - 1.0, boss_z1 + 1.0)], engine=ENGINE
    )
    parts.append(boss)

    # small moulded peg beside the output boss (GO-9MG only)
    if spec["peg"] is not None:
        peg_x, peg_d, peg_z1 = spec["peg"]
        peg = frustum(peg_d, peg_d * 0.9, case_top - 1.0, peg_z1)
        peg.apply_translation([spec["shaft_x"] + peg_x, 0.0, 0.0])
        parts.append(peg)

    # splined output shaft
    shaft_d, shaft_root_d, shaft_teeth, shaft_z0, shaft_z1, screw_d = spec["shaft"]
    shaft = prism(spline_polygon(shaft_d, shaft_root_d, shaft_teeth), shaft_z0, shaft_z1)
    shaft.apply_translation([spec["shaft_x"], 0.0, 0.0])
    parts.append(shaft)

    # cable stub
    if CABLE_LEN > 0.0:
        cable_d, cable_z = spec["cable"]
        start = -half_l + 4.0
        end = -half_l - CABLE_LEN
        cable = trimesh.creation.cylinder(radius=cable_d / 2.0, height=start - end, sections=32)
        cable.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2.0, [0, 1, 0]))
        cable.apply_translation([(start + end) / 2.0, 0.0, cable_z])
        parts.append(cable)

    servo = trimesh.boolean.union(parts, engine=ENGINE)

    # centre horn-screw hole, open at the shaft tip and 4.5 mm deep
    screw = trimesh.creation.cylinder(radius=screw_d / 2.0, height=8.0, sections=32)
    screw.apply_translation([spec["shaft_x"], 0.0, shaft_z1 + 0.5 - 4.0])
    servo = trimesh.boolean.difference([servo, screw], engine=ENGINE)

    servo.process(validate=True)
    return servo


def slice_xy(mesh, z):
    """XY cross-section at height z -> (xmin, xmax, ymin, ymax) of the cut lines."""
    lines = trimesh.intersections.mesh_plane(
        mesh, plane_origin=[0.0, 0.0, z], plane_normal=[0.0, 0.0, 1.0]
    )
    return lines.reshape(-1, 3)


def radial_wall(points, cx, cy):
    """Smallest XY distance from (cx, cy) to the section lines (hole wall probe)."""
    return float(np.hypot(points[:, 0] - cx, points[:, 1] - cy).min())


def export(mesh, name, spec):
    path = OUT_DIR / f"{name}.stl"
    mesh.export(path)
    lo, hi = mesh.bounds
    shaft_d, _, shaft_teeth, _, shaft_top, screw_d = spec["shaft"]
    flange_z = spec["flange_z"]
    flange_mid = flange_z + spec["flange_t"] / 2.0

    case = slice_xy(mesh, 2.0)
    flange = slice_xy(mesh, flange_mid)
    screw = slice_xy(mesh, shaft_top - 0.5)
    slot_probe = radial_wall(flange, spec["hole_x"], 0.0)
    screw_probe = radial_wall(screw, spec["shaft_x"], 0.0)

    print(f"\n{name}.stl")
    print(f"  {spec['label']}")
    print(f"  watertight={mesh.is_watertight}  faces={len(mesh.faces)}  "
          f"volume={mesh.volume / 1000.0:.2f} cm3  real weight {spec['weight_g']:.0f} g")
    print(f"  bbox   X {lo[0]:7.2f}..{hi[0]:6.2f}   Y {hi[1] - lo[1]:5.2f} wide   "
          f"Z {lo[2]:.2f}..{hi[2]:.2f}")
    print(f"  case   at z=2   X {case[:, 0].max() - case[:, 0].min():6.2f}  "
          f"Y {case[:, 1].max() - case[:, 1].min():6.2f}"
          f"   (spec {spec['case_l']:.2f} x {spec['case_w']:.2f})")
    print(f"  flange at z={flange_mid:5.2f} X {flange[:, 0].max() - flange[:, 0].min():6.2f}  "
          f"Y {flange[:, 1].max() - flange[:, 1].min():6.2f}"
          f"   (spec {spec['flange_l']:.2f} x {spec['flange_w']:.2f})")
    print(f"  shaft  x={spec['shaft_x']:+.2f}  tip z={hi[2]:.2f} (spec {shaft_top:.2f})  "
          f"dia {shaft_d:.1f} {shaft_teeth}T")
    print(f"  holes  slots 2x {spec['hole_d']} on {2 * spec['hole_x']:.2f} "
          f"(wall probe {slot_probe:.2f}, expect {spec['hole_d'] / 2.0:.2f})   "
          f"horn screw {screw_d} (probe {screw_probe:.2f}, expect {screw_d / 2.0:.2f})")
    return path


SERVOS = {
    "kavan_go17mg_servo": dict(
        label="KAVAN GO-17MG  (analog, metal gears, bushing, 17 g)",
        case_l=28.3,
        case_w=13.3,
        case_top=26.4,          # derived: case shoulder below the 29.75 boss
        case_corner_r=2.0,
        case_top_r=2.2,
        bottom_r=0.8,
        # (x of the chamfer start, z at the far end) - sloped top at the cable-far end
        top_chamfer=(10.3, 22.6),
        flange_l=37.75,
        flange_w=13.5,
        flange_t=2.0,
        flange_z=19.4,
        flange_r=1.8,
        hole_d=3.5,
        hole_x=17.0,            # derived: 37.75 plate with 1.875 mm slot inset
        boss=(25.0, 14.0, 29.75, 12.6),   # z0, dia z0, z1, dia z1
        peg=None,
        shaft=(4.0, 3.5, 20, 27.5, 34.0, 2.0),  # tip dia, root dia, teeth, z0, tip z, screw dia
        shaft_x=-5.8,
        cable=(3.4, 5.5),
        weight_g=17.0,
    ),
    "kavan_go9mg_servo": dict(
        label="KAVAN GO-9MG  (digital, steel gears, 1 BB, 11 g)",
        case_l=23.0,
        case_w=12.1,
        case_top=21.4,
        case_corner_r=1.8,
        case_top_r=2.0,
        bottom_r=0.7,
        top_chamfer=None,
        flange_l=31.8,
        flange_w=12.1,
        flange_t=2.0,
        flange_z=17.1,
        flange_r=1.6,
        hole_d=2.2,
        hole_x=14.0,            # printed: 28 spacing, 8.57 / 19.43 about the shaft
        boss=(20.0, 14.8, 26.4, 11.4),
        peg=(5.8, 4.0, 25.6),             # offset from shaft, dia, top z
        shaft=(5.0, 4.5, 21, 24.0, 29.6, 2.2),   # dia 5 [21T]
        shaft_x=-5.45,
        cable=(3.4, 4.5),
        weight_g=11.0,
    ),
}


def main():
    for name, spec in SERVOS.items():
        export(build_servo(spec), name, spec)


if __name__ == "__main__":
    main()
