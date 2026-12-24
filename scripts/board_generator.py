#!/usr/bin/env python3
"""Generate a staggered-hole mounting board.

Width is X, height is Y, and thickness is Z. The plate starts at Z=0.
"""

import argparse
import math
import re
from pathlib import Path

import manifold3d as m3d
import numpy as np
import trimesh

BASE_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = BASE_DIR / "models" / "hardware" / "board"

DEFAULT_WIDTH = 51.1
DEFAULT_HEIGHT = 44.1
DEFAULT_THICKNESS = 4.5
MIN_WEB = 0.8
EDGE_WEB = 0.8
HOLE_SEGMENTS = 64


def hole_diameter(size):
    match = re.fullmatch(r"(?:m)?(\d+(?:\.\d+)?)", size.lower())
    if match is None:
        raise ValueError("--hole must be a screw size such as m3 or 3")
    return float(match.group(1)) * 1.10


def pattern_centers(width, height, diameter):
    horizontal_pitch = diameter + MIN_WEB
    row_pitch = horizontal_pitch * math.sqrt(3.0) / 2.0
    edge = diameter / 2.0 + EDGE_WEB
    max_x = width / 2.0 - edge
    max_y = height / 2.0 - edge
    if max_x < 0.0 or max_y < 0.0:
        raise ValueError("Board is too small for the requested hole size and edge material")

    points = []
    row_count = int(math.floor(max_y / row_pitch))
    for row in range(-row_count, row_count + 1):
        y = row * row_pitch
        offset = (row % 2) * horizontal_pitch / 2.0
        first = math.ceil((-max_x - offset) / horizontal_pitch)
        last = math.floor((max_x - offset) / horizontal_pitch)
        for column in range(first, last + 1):
            points.append((column * horizontal_pitch + offset, y))

    if not points:
        raise ValueError("No holes fit within the requested board dimensions")
    centers = np.asarray(points)
    centers -= (centers.min(axis=0) + centers.max(axis=0)) / 2.0
    return centers, horizontal_pitch, row_pitch


def make_board(width, height, thickness, diameter):
    centers, horizontal_pitch, row_pitch = pattern_centers(width, height, diameter)
    plate = m3d.CrossSection.square((width, height), center=True)
    holes = [
        m3d.CrossSection.circle(diameter / 2.0, HOLE_SEGMENTS).translate(tuple(center))
        for center in centers
    ]
    section = m3d.CrossSection.batch_boolean([plate] + holes, m3d.OpType.Subtract)
    solid = m3d.Manifold.extrude(section, thickness)
    if solid.status() != m3d.Error.NoError or solid.is_empty():
        raise RuntimeError(f"Geometry generation failed: {solid.status()}")
    return solid, centers, horizontal_pitch, row_pitch


def to_mesh(solid):
    data = solid.to_mesh()
    mesh = trimesh.Trimesh(
        vertices=np.asarray(data.vert_properties)[:, :3].astype(float),
        faces=np.asarray(data.tri_verts, dtype=np.int64),
        process=False,
    )
    if not mesh.is_watertight or not mesh.is_volume:
        raise RuntimeError("Generated mesh is not a closed solid")
    return mesh


def parse_arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hole", default="m3", help="Screw size; diameter is increased by 10 percent")
    parser.add_argument("--width", type=float, default=DEFAULT_WIDTH, help="Board width in X, mm")
    parser.add_argument("--height", type=float, default=DEFAULT_HEIGHT, help="Board height in Y, mm")
    parser.add_argument("--thickness", type=float, default=DEFAULT_THICKNESS, help="Plate thickness in Z, mm")
    parser.add_argument("--output", type=Path, help="Output STL path")
    return parser.parse_args()


def main():
    arguments = parse_arguments()
    try:
        diameter = hole_diameter(arguments.hole)
        if arguments.width <= 0.0 or arguments.height <= 0.0:
            raise ValueError("--width and --height must be positive")
        if not 4.0 <= arguments.thickness <= 5.0:
            raise ValueError("--thickness must be between 4 and 5 mm")
        solid, centers, pitch, row_pitch = make_board(
            arguments.width, arguments.height, arguments.thickness, diameter
        )
    except ValueError as error:
        raise SystemExit(str(error)) from error

    mesh = to_mesh(solid)
    output = arguments.output or OUT_DIR / f"board_{arguments.hole}_{arguments.width:g}x{arguments.height:g}x{arguments.thickness:g}.stl"
    output.parent.mkdir(parents=True, exist_ok=True)
    mesh.export(output)
    print(f"{output}: watertight={mesh.is_watertight} holes={len(centers)}")
    print(f"board {arguments.width:g} x {arguments.height:g} x {arguments.thickness:g} mm")
    print(f"hole diameter {diameter:.2f} mm; horizontal pitch {pitch:.2f} mm; row pitch {row_pitch:.2f} mm")
    print(f"volume {mesh.volume:.1f} mm3; extents {mesh.extents.round(2).tolist()} mm")


if __name__ == "__main__":
    main()
