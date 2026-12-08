import sys
import numpy as np
import trimesh
from pathlib import Path
from matplotlib.font_manager import FontProperties
from matplotlib.path import Path as GlyphPath
from matplotlib.textpath import TextPath

OUT_DIR = Path(__file__).resolve().parent

LINE_WIDTH = 0.4
WALL_LAYERS = 2
WALL = LINE_WIDTH * WALL_LAYERS
FLOOR = WALL
TARGET_HEIGHT = 40.0
SCALE_SPAN = 1.0
MARK_STEP_ML = 10.0
MARK_START_ML = 10.0
MAJOR_STEP_ML = 50.0
NUMBER_STEP_ML = 20.0
RIB_DEPTH = 0.8
RIB_MINOR = 0.8
RIB_MAJOR = 1.6
HEADROOM = 10.0

DIGIT_HEIGHT = 2.6
GLYPH_STEP = 0.15
FONT = FontProperties(family="DejaVu Sans", weight="bold")

FACES = [
    ((0.0, 1.0, 0.0), (1.0, 0.0, 0.0)),
    ((0.0, -1.0, 0.0), (-1.0, 0.0, 0.0)),
    ((-1.0, 0.0, 0.0), (0.0, 1.0, 0.0)),
    ((1.0, 0.0, 0.0), (0.0, -1.0, 0.0)),
]


def box(extents, center):
    mesh = trimesh.creation.box(extents=extents)
    mesh.apply_translation(center)
    return mesh


def face_box(outer_side, face, u_center, v_center, du, dv):
    u = np.array(face[0])
    normal = np.array(face[1])
    extents = np.abs(u) * du + np.array([0.0, 0.0, dv]) + np.abs(normal) * RIB_DEPTH
    center = u * u_center + np.array([0.0, 0.0, v_center]) + normal * (outer_side / 2.0 + RIB_DEPTH / 2.0)
    mesh = trimesh.creation.box(extents=extents)
    mesh.apply_translation(center)
    return mesh


def make_number(outer_side, face, v_center, value):
    path = TextPath((0.0, 0.0), str(int(value)), size=100.0, prop=FONT)
    bounds = path.get_extents()
    scale = DIGIT_HEIGHT / bounds.height
    width = bounds.width * scale
    rows = int(np.ceil(DIGIT_HEIGHT / GLYPH_STEP))
    cols = int(np.ceil(width / GLYPH_STEP))
    us = (np.arange(cols) + 0.5) * GLYPH_STEP - width / 2.0
    vs = (np.arange(rows) + 0.5) * GLYPH_STEP - DIGIT_HEIGHT / 2.0
    grid_u, grid_v = np.meshgrid(us, vs)
    points = np.column_stack([
        bounds.x0 + (grid_u.ravel() + width / 2.0) / scale,
        bounds.y0 + (grid_v.ravel() + DIGIT_HEIGHT / 2.0) / scale,
    ])
    inside = np.zeros(len(points), dtype=bool)
    for ring in path.to_polygons():
        if len(ring) >= 3:
            inside ^= GlyphPath(ring).contains_points(points)
    inside = inside.reshape(rows, cols)
    parts = []
    for row in range(rows):
        col = 0
        while col < cols:
            if not inside[row, col]:
                col += 1
                continue
            start = col
            while col < cols and inside[row, col]:
                col += 1
            du = (col - start) * GLYPH_STEP
            u_center = us[start] - GLYPH_STEP / 2.0 + du / 2.0
            parts.append(face_box(outer_side, face, u_center, v_center + vs[row], du, GLYPH_STEP))
    return parts


def parse_target(text):
    value = float(text.lower().replace("ml", "").strip())
    if value <= 0.0:
        raise ValueError("target volume must be positive")
    return value


def make_cup(inner_side, inner_height):
    outer_side = inner_side + 2.0 * WALL
    total_height = FLOOR + inner_height
    outer = box([outer_side, outer_side, total_height], [0.0, 0.0, total_height / 2.0])
    cavity = box([inner_side, inner_side, inner_height + WALL], [0.0, 0.0, FLOOR + (inner_height + WALL) / 2.0])
    return trimesh.boolean.difference([outer, cavity], engine="manifold")


def make_rib(outer_side, z_center, height):
    outer = box([outer_side + 2.0 * RIB_DEPTH, outer_side + 2.0 * RIB_DEPTH, height], [0.0, 0.0, z_center])
    inner = box([outer_side, outer_side, height + 2.0], [0.0, 0.0, z_center])
    return trimesh.boolean.difference([outer, inner], engine="manifold")


def make_marks(outer_side, inner_area, target_ml):
    parts = []
    max_ml = target_ml * (1.0 + SCALE_SPAN / 2.0)
    count = int(round((max_ml - MARK_START_ML) / MARK_STEP_ML))
    for index in range(count + 1):
        ml = MARK_START_ML + index * MARK_STEP_ML
        z_center = FLOOR + ml * 1000.0 / inner_area
        height = RIB_MAJOR if abs(ml / MAJOR_STEP_ML - round(ml / MAJOR_STEP_ML)) < 1e-6 else RIB_MINOR
        parts.append(make_rib(outer_side, z_center, height))
        if abs(ml / NUMBER_STEP_ML - round(ml / NUMBER_STEP_ML)) < 1e-6:
            v_center = z_center - height / 2.0 - 0.1 - DIGIT_HEIGHT / 2.0
            for face in FACES:
                parts.extend(make_number(outer_side, face, v_center, ml))
    return parts


def make_container(target_ml):
    inner_area = target_ml * 1000.0 / TARGET_HEIGHT
    inner_side = np.sqrt(inner_area)
    max_ml = target_ml * (1.0 + SCALE_SPAN / 2.0)
    inner_height = max_ml * 1000.0 / inner_area + HEADROOM
    parts = [make_cup(inner_side, inner_height)]
    parts.extend(make_marks(inner_side + 2.0 * WALL, inner_area, target_ml))
    mesh = trimesh.boolean.union(parts, engine="manifold")
    mesh.fix_normals()
    if mesh.volume < 0.0:
        mesh.invert()
    return mesh


def export(mesh, target_ml):
    name = f"measuring_container_{target_ml:g}ml.stl"
    path = OUT_DIR / name
    mesh.export(path)
    print(f"{name}: watertight={mesh.is_watertight} volume={mesh.volume:.1f} mm3")
    print(f"  bounds={mesh.bounds.round(2).tolist()} extents={mesh.extents.round(2).tolist()}")


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: generate.py <volume>ml, e.g. generate.py 100ml")
    target_ml = parse_target(sys.argv[1])
    export(make_container(target_ml), target_ml)


if __name__ == "__main__":
    main()
