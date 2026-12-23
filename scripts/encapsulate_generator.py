import argparse
import zipfile
import numpy as np
import trimesh
import manifold3d
from pathlib import Path

LINE_WIDTH = 0.4
SHELL_THICKNESS = 2.0 * LINE_WIDTH
BOTTOM_DEPTH = 2.0
OVERHANG_TILT = 0.7
FILAMENTS = [
    ("filament_0_clear_petg", "#FFE8E8E8"),
    ("filament_1_petg_cf", "#FF2B2B2B"),
]


def load_mesh(path):
    mesh = trimesh.load(path)
    if isinstance(mesh, trimesh.Scene):
        mesh = mesh.dump(concatenate=True)
    mesh.merge_vertices()
    if not mesh.is_watertight:
        trimesh.repair.fill_holes(mesh)
        trimesh.repair.fix_normals(mesh)
    return mesh


def to_manifold(mesh):
    return manifold3d.Manifold(manifold3d.Mesh(
        vert_properties=np.asarray(mesh.vertices, dtype=np.float32),
        tri_verts=np.asarray(mesh.faces, dtype=np.uint32),
    ))


def to_mesh(manifold):
    data = manifold.to_mesh()
    return trimesh.Trimesh(
        vertices=np.asarray(data.vert_properties)[:, :3].astype(float),
        faces=np.asarray(data.tri_verts),
        process=False,
    )


def prism(triangle, z_bottom):
    top = np.asarray(triangle, dtype=float)
    low = top.copy()
    low[:, 2] = z_bottom
    vertices = np.vstack([top, low])
    faces = [[0, 1, 2], [3, 4, 5]]
    for index in range(3):
        next_index = (index + 1) % 3
        faces.append([index, next_index, 3 + next_index])
        faces.append([index, 3 + next_index, 3 + index])
    mesh = trimesh.Trimesh(vertices=vertices, faces=np.array(faces), process=False)
    trimesh.repair.fix_normals(mesh)
    if mesh.volume < 0.0:
        mesh.invert()
    return mesh


def fill_bottom(manifold, depth):
    mesh = to_mesh(manifold)
    z_bottom = float(mesh.bounds[0][2])
    normals = mesh.face_normals
    centers = mesh.triangles_center
    selected = (normals[:, 2] < -OVERHANG_TILT) & (centers[:, 2] > z_bottom + 0.05) & (centers[:, 2] <= z_bottom + depth)
    count = int(selected.sum())
    if count == 0:
        return manifold, 0
    parts = [manifold]
    for triangle in mesh.vertices[mesh.faces[selected]]:
        parts.append(to_manifold(prism(triangle, z_bottom)))
    return manifold3d.Manifold.batch_boolean(parts, manifold3d.OpType.Add), count


def make_shell(body, thickness, additive):
    kernel = manifold3d.Manifold.cube([2.0 * thickness] * 3, center=True)
    if additive:
        return body.minkowski_sum(kernel) - body, body
    core = body.minkowski_difference(kernel)
    return body - core, core


def overhang_area(manifold):
    mesh = to_mesh(manifold)
    mask = mesh.face_normals[:, 2] < -OVERHANG_TILT
    mask &= mesh.triangles_center[:, 2] > mesh.bounds[0][2] + 0.05
    return float(mesh.area_faces[mask].sum())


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


def main():
    parser = argparse.ArgumentParser(description="Drop hanging bottom faces to the bed and wrap the part in a 2-filament shell")
    parser.add_argument("input", type=Path)
    parser.add_argument("--out", type=Path, default=None, help="output stem, default <input>-encapsulated")
    parser.add_argument("--shell", type=float, default=SHELL_THICKNESS)
    parser.add_argument("--bottom-depth", type=float, default=BOTTOM_DEPTH)
    parser.add_argument("--no-fill", action="store_true")
    parser.add_argument("--add-skin", action="store_true", help="grow the part instead of carving the skin out of it")
    parser.add_argument("--no-stl", action="store_true")
    parser.add_argument("--no-shell", action="store_true")
    arguments = parser.parse_args()

    out_stem = arguments.out or arguments.input.with_name(arguments.input.stem + "-encapsulated")
    body = to_manifold(load_mesh(arguments.input))
    before = overhang_area(body)

    filled = 0
    if not arguments.no_fill:
        body, filled = fill_bottom(body, arguments.bottom_depth)
    body_mesh = to_mesh(body)
    print(f"{arguments.input.name}: volume {body.volume():.1f} faces {body.num_tri()} filled {filled} faces")
    print(f"  overhang {before:.1f} -> {overhang_area(body):.1f} mm2")

    if not arguments.no_stl:
        body_mesh.export(out_stem.with_suffix(".stl"))
        print(f"  wrote {out_stem.with_suffix('.stl').name}")

    if not arguments.no_shell:
        shell, core = make_shell(body, arguments.shell, arguments.add_skin)
        shell_mesh = to_mesh(shell)
        core_mesh = to_mesh(core)
        write_3mf(out_stem.with_suffix(".3mf"), out_stem.stem,
                  [("skin", shell_mesh), ("core", core_mesh)])
        print(f"  skin {shell.volume():.1f} core {core.volume():.1f} thickness {arguments.shell}")
        print(f"  wrote {out_stem.with_suffix('.3mf').name}")


if __name__ == "__main__":
    main()
