#!/usr/bin/env python3
"""Generate a stackable filament calibration case with an embossed label.

The body is an open tray. A locating ring on the underside fits inside the tray
below. A vertical dovetail tab on the right slides into the matching socket on
the left when two cases are pushed together sideways. Every case is identical.
"""

import argparse
from pathlib import Path

import manifold3d as m3d
import matplotlib
import numpy as np
import trimesh
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath

BASE_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = BASE_DIR / "models" / "filament-case"

LENGTH = 110.0
WIDTH = 70.0
HEIGHT = 32.0
WALL = 3.0
FLOOR = 4.0
CORNER_RADIUS = 5.0
FIT_CLEARANCE = 0.3
VERTICAL_CLEARANCE = 0.1
SIDE_TAB_LENGTH = 3.4
SIDE_TAB_HEIGHT = 16.0
SIDE_TAB_Z = 8.0
LABEL_HEIGHT = 5.0
BRAND_HEIGHT = 3.0
TEXT_EMBOSS = 0.8


def rounded_rectangle(length, width, radius):
    half_length = length / 2.0 - radius
    half_width = width / 2.0 - radius
    contours = []
    for center_x, center_y, start in (
        (half_length, half_width, 0.0),
        (-half_length, half_width, 90.0),
        (-half_length, -half_width, 180.0),
        (half_length, -half_width, 270.0),
    ):
        for angle in np.linspace(start, start + 90.0, 12):
            radians = np.radians(angle)
            contours.append((center_x + radius * np.cos(radians), center_y + radius * np.sin(radians)))
    return m3d.CrossSection([np.asarray(contours)], fillrule=m3d.FillRule.Positive)


def text_solid(text, target_height, max_width):
    if not text.strip():
        return None
    font_path = str(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans.ttf")
    path = TextPath((0.0, 0.0), text, size=100.0, prop=FontProperties(fname=font_path, weight="bold"))
    bounds = path.get_extents()
    if bounds.width <= 0.0 or bounds.height <= 0.0:
        return None
    contours = []
    for polygon in path.to_polygons():
        points = np.asarray(polygon[:, :2], dtype=np.float64)
        if len(points) > 1 and np.array_equal(points[0], points[-1]):
            points = points[:-1]
        if len(points) >= 3:
            contours.append(points)
    section = m3d.CrossSection(contours, fillrule=m3d.FillRule.EvenOdd)
    scale = min(target_height / bounds.height, max_width / bounds.width)
    section = section.scale((scale, scale))
    min_x, min_y, max_x, max_y = section.bounds()
    section = section.translate((-(min_x + max_x) / 2.0, -(min_y + max_y) / 2.0))
    return section.extrude(TEXT_EMBOSS + 0.4)


def make_locating_ring():
    outer = rounded_rectangle(
        LENGTH - 2.0 * WALL - 2.0 * FIT_CLEARANCE,
        WIDTH - 2.0 * WALL - 2.0 * FIT_CLEARANCE,
        CORNER_RADIUS - WALL - FIT_CLEARANCE,
    ).extrude(3.2).translate((0.0, 0.0, -3.0))
    inner = rounded_rectangle(
        LENGTH - 2.0 * WALL - 2.0 * FIT_CLEARANCE - 2.0 * 1.6,
        WIDTH - 2.0 * WALL - 2.0 * FIT_CLEARANCE - 2.0 * 1.6,
        CORNER_RADIUS - WALL - FIT_CLEARANCE - 1.6,
    ).extrude(3.6).translate((0.0, 0.0, -3.2))
    return outer - inner


def make_side_tab():
    inner_x = LENGTH / 2.0 - 0.4
    outer_x = LENGTH / 2.0 + SIDE_TAB_LENGTH
    profile = [(inner_x, -4.0), (outer_x, -6.0), (outer_x, 6.0), (inner_x, 4.0)]
    return m3d.CrossSection(
        [np.asarray(profile, dtype=np.float64)], fillrule=m3d.FillRule.Positive
    ).extrude(SIDE_TAB_HEIGHT).translate((0.0, 0.0, SIDE_TAB_Z))


def make_side_socket():
    inner_x = -LENGTH / 2.0 + SIDE_TAB_LENGTH + 0.4
    outer_x = -LENGTH / 2.0 - FIT_CLEARANCE
    half_bottom = 4.0 + FIT_CLEARANCE
    half_top = 6.0 + FIT_CLEARANCE
    profile = [(outer_x, -half_bottom), (inner_x, -half_top), (inner_x, half_top), (outer_x, half_bottom)]
    if m3d.CrossSection([np.asarray(profile)], fillrule=m3d.FillRule.Positive).is_empty():
        profile.reverse()
    return m3d.CrossSection(
        [np.asarray(profile, dtype=np.float64)], fillrule=m3d.FillRule.Positive
    ).extrude(HEIGHT + 2.0).translate((0.0, 0.0, -1.0))


def make_body(name, brand):
    outer = rounded_rectangle(LENGTH, WIDTH, CORNER_RADIUS).extrude(HEIGHT - VERTICAL_CLEARANCE)
    cavity = rounded_rectangle(LENGTH - 2.0 * WALL, WIDTH - 2.0 * WALL, CORNER_RADIUS - WALL).extrude(HEIGHT - FLOOR + 1.0).translate((0.0, 0.0, FLOOR))
    body = outer - cavity
    body = body + make_locating_ring()
    body = body + make_side_tab()
    body = body - make_side_socket()

    name_text = text_solid(name.upper(), LABEL_HEIGHT, LENGTH - 2.0 * WALL - 8.0)
    brand_text = text_solid(brand.upper(), BRAND_HEIGHT, LENGTH - 2.0 * WALL - 8.0) if brand else None
    if name_text is not None:
        body = body + name_text.translate((0.0, 3.0 if brand else 0.0, FLOOR - 0.2))
    if brand_text is not None:
        body = body + brand_text.translate((0.0, -LABEL_HEIGHT / 2.0 - 2.0, FLOOR - 0.2))
    return body


def to_mesh(solid):
    data = solid.to_mesh()
    return trimesh.Trimesh(
        vertices=np.asarray(data.vert_properties)[:, :3].astype(float),
        faces=np.asarray(data.tri_verts, dtype=np.int64),
        process=False,
    )


def slug(text):
    value = "".join(character.lower() if character.isalnum() else "_" for character in text.strip())
    return "_".join(part for part in value.split("_") if part)


def parse_arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True, help="Filament or calibration name shown on the case")
    parser.add_argument("--brand", default="", help="Optional brand shown below the name")
    parser.add_argument("--output", type=Path, default=OUT_DIR, help="Directory for the generated STL")
    return parser.parse_args()


def main():
    arguments = parse_arguments()
    if not arguments.name.strip():
        raise SystemExit("--name cannot be empty")
    if arguments.brand and not arguments.brand.strip():
        raise SystemExit("--brand cannot be empty")
    solid = make_body(arguments.name, arguments.brand)
    if solid.status() != m3d.Error.NoError or solid.is_empty():
        raise RuntimeError(f"Geometry generation failed: {solid.status()}")
    mesh = to_mesh(solid)
    if not mesh.is_watertight or not mesh.is_volume:
        raise RuntimeError("Generated mesh is not a closed solid")
    arguments.output.mkdir(parents=True, exist_ok=True)
    filename = "_".join(part for part in (slug(arguments.brand), slug(arguments.name), "filament_case.stl") if part)
    path = arguments.output / filename
    mesh.export(path)
    print(f"{path}: watertight={mesh.is_watertight} volume={mesh.volume:.1f} mm3")
    print(f"body {LENGTH:g} x {WIDTH:g} x {HEIGHT:g} mm; overall bounds {mesh.extents.round(2).tolist()} mm")
    print("stack vertically; right dovetail slides into the next case's left socket")


if __name__ == "__main__":
    main()
