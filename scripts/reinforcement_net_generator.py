import sys
import zipfile
import numpy as np
import trimesh
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent.parent / "models" / "reinforcement-net"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SIZE = 200.0
CELL = 6.0
HALF = SIZE / 2.0
LINE_WIDTH = 0.4
FIRST_LAYER = 0.2
PRINT_LAYER = 0.12

VERSIONS = {
    "A": (3, 3),
    "B": (4, 3),
    "C": (4, 4),
    "D": (3, 4),
}

END_CAP_LINES = 2
FILAMENTS = [
    ("filament_0_clear_petg", "#FFE8E8E8"),
    ("filament_1_petg_cf", "#FF2B2B2B"),
]


def lattice_segments():
    radius = CELL / 2.0
    row_step = CELL * np.sqrt(3.0) / 2.0
    row_count = int(np.ceil(HALF / row_step)) + 2
    col_count = int(np.ceil(HALF / CELL)) + 2
    angles = np.radians(np.arange(6) * 60.0)
    segments = []
    for row in range(-row_count, row_count + 1):
        y = row * row_step
        x_offset = (row % 2) * radius
        for col in range(-col_count, col_count + 1):
            cx = col * CELL + x_offset
            if max(abs(cx), abs(y)) > HALF + CELL:
                continue
            ring = [(cx + radius * np.cos(a), y + radius * np.sin(a)) for a in angles]
            for k in range(6):
                segments.append((ring[k], ring[(k + 1) % 6]))
    return segments


def strut_box(start, end, width, z_bottom, height):
    direction = np.array([end[0] - start[0], end[1] - start[1], 0.0])
    length = float(np.linalg.norm(direction))
    mesh = trimesh.creation.box(extents=[length, width, height])
    angle = np.arctan2(direction[1], direction[0])
    mesh.apply_transform(trimesh.transformations.rotation_matrix(angle, [0.0, 0.0, 1.0]))
    mesh.apply_translation([(start[0] + end[0]) / 2.0, (start[1] + end[1]) / 2.0, z_bottom + height / 2.0])
    return mesh


def slab(size, z_bottom, height):
    mesh = trimesh.creation.box(extents=[size, size, height])
    mesh.apply_translation([0.0, 0.0, z_bottom + height / 2.0])
    return mesh


def build_lattice(segments, width, z_bottom, height, size):
    parts = [strut_box(start, end, width, z_bottom, height) for start, end in segments]
    mesh = trimesh.boolean.union(parts, engine="manifold")
    mesh = trimesh.boolean.intersection([mesh, slab(size, z_bottom, height)], engine="manifold")
    if mesh is None or not mesh.is_volume:
        raise RuntimeError("lattice boolean produced no volume")
    mesh.fix_normals()
    return mesh


def make_net(version):
    lines, layers = VERSIONS[version]
    width = lines * LINE_WIDTH
    height = FIRST_LAYER + (layers - 1) * PRINT_LAYER
    segments = lattice_segments()
    body = build_lattice(segments, width, 0.0, height, SIZE)
    core_z = FIRST_LAYER
    core_height = (layers - 2) * PRINT_LAYER
    core_size = SIZE - 2.0 * END_CAP_LINES * LINE_WIDTH
    core = build_lattice(segments, width - 2.0 * LINE_WIDTH, core_z, core_height, core_size)
    skin = trimesh.boolean.difference([body, core], engine="manifold")
    if skin is None or not skin.is_volume:
        raise RuntimeError("skin difference produced no volume")
    skin.fix_normals()
    return skin, core, width, height


def mesh_xml(mesh):
    vertices = "".join(
        f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in mesh.vertices
    )
    triangles = "".join(
        f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in mesh.faces
    )
    return f"<mesh><vertices>{vertices}</vertices><triangles>{triangles}</triangles></mesh>"


def write_3mf(path, name, parts):
    materials = "".join(
        f'<base name="{material}" displaycolor="{color}"/>' for material, color in FILAMENTS
    )
    objects = "".join(
        f'<object id="{10 + index}" type="model" name="{part_name}" pid="1" pindex="{index}">'
        f"{mesh_xml(mesh)}</object>"
        for index, (part_name, mesh) in enumerate(parts)
    )
    components = "".join(
        f'<component objectid="{10 + index}" pid="1" pindex="{index}"/>'
        for index in range(len(parts))
    )
    model = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
        f'<resources><basematerials id="1">{materials}</basematerials>'
        f"{objects}"
        f'<object id="2" type="model" name="{name}"><components>{components}</components></object>'
        "</resources>"
        '<build><item objectid="2"/></build>'
        "</model>"
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
        "</Types>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
        "</Relationships>"
    )
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("_rels/.rels", rels)
        archive.writestr("3D/3dmodel.model", model)


def export(version):
    skin, core, width, height = make_net(version)
    name = f"reinforcement_net_{version}"
    path = OUT_DIR / f"{name}.3mf"
    write_3mf(path, name, [("skin", skin), ("core", core)])
    print(f"{path.name}: width={width:.1f} height={height:.2f}")
    print(f"  skin {skin.volume:.1f} mm3 watertight={skin.is_watertight} faces={len(skin.faces)}")
    print(f"  core {core.volume:.1f} mm3 watertight={core.is_watertight} faces={len(core.faces)}")


def main():
    arguments = sys.argv[1:]
    versions = [argument.upper() for argument in arguments] if arguments else list(VERSIONS)
    for version in versions:
        if version not in VERSIONS:
            raise SystemExit(f"unknown version {version}; use one of {', '.join(VERSIONS)}")
        export(version)


if __name__ == "__main__":
    main()
