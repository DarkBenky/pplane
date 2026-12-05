import numpy as np
import trimesh
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = BASE_DIR / "models" / "hardware"
OUT_DIR.mkdir(parents=True, exist_ok=True)

INSERT_CHAMFER_OUTER = 0.3
INSERT_CHAMFER_INNER = 0.2

INSERTS = {
    2: (3.5, 4.0, 1.6),
    3: (3.95, 5.92, 2.4),
    4: (5.3, 6.4, 3.2),
    5: (6.4, 7.5, 4.1),
    6: (8.0, 9.0, 5.0),
}

SCREWS = {
    2: (2.0, 0.4, 1.65, 3.8, 2.0, 1.5, 1.0),
    3: (3.0, 0.5, 2.5, 5.5, 3.0, 2.5, 1.6),
    4: (4.0, 0.7, 3.3, 7.0, 4.0, 3.0, 2.0),
    5: (5.0, 0.8, 4.2, 8.5, 5.0, 4.0, 2.5),
    6: (6.0, 1.0, 5.0, 10.0, 6.0, 5.0, 3.0),
}
SCREW_LENGTHS = [6, 8, 10, 12, 16, 20, 25]

NUTS = {
    2: (4.0, 1.6, 1.6),
    3: (5.5, 2.4, 2.5),
    4: (7.0, 3.2, 3.3),
    5: (8.0, 4.0, 4.2),
    6: (10.0, 5.0, 5.0),
}

SPACERS = {
    2: (2.2, 4.0),
    3: (3.2, 5.0),
    4: (4.3, 6.0),
    5: (5.3, 8.0),
    6: (6.4, 10.0),
}
SPACER_HEIGHTS = [1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25]

WASHERS = {
    2: (5.0, 2.2, 0.3),
    3: (7.0, 3.2, 1.0),
    4: (8.0, 4.3, 0.8),
    5: (10.0, 5.3, 1.0),
    6: (12.0, 6.4, 1.6),
}


def cyl(radius, height, z, sections=64):
    m = trimesh.creation.cylinder(radius=radius, height=height, sections=sections)
    m.apply_translation([0.0, 0.0, z])
    return m


def hexprism(across_flats, height, z, sections=6):
    radius = across_flats / np.sqrt(3.0)
    m = trimesh.creation.cylinder(radius=radius, height=height, sections=sections)
    m.apply_translation([0.0, 0.0, z])
    return m


def helix_tube(path_radius, tube_radius, pitch, height, section_steps=8, steps_per_turn=32):
    turns = height / pitch
    count = int(turns * steps_per_turn) + 1
    t = np.linspace(0.0, 2.0 * np.pi * turns, count)
    z = np.linspace(0.0, height, count)
    centers = np.column_stack([path_radius * np.cos(t), path_radius * np.sin(t), z])
    tangents = np.gradient(centers, axis=0)
    tangents /= np.linalg.norm(tangents, axis=1)[:, None]
    normals = np.zeros_like(centers)
    binormals = np.zeros_like(centers)
    for i, tangent in enumerate(tangents):
        reference = np.array([0.0, 0.0, 1.0]) if abs(tangent[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        normal = np.cross(tangent, reference)
        normal /= np.linalg.norm(normal)
        binormal = np.cross(tangent, normal)
        normals[i] = normal
        binormals[i] = binormal
    angles = np.linspace(0.0, 2.0 * np.pi, section_steps, endpoint=False)
    vertices = []
    for i in range(count):
        for angle in angles:
            point = centers[i] + tube_radius * (np.cos(angle) * normals[i] + np.sin(angle) * binormals[i])
            vertices.append(point)
    faces = []
    for i in range(count - 1):
        for j in range(section_steps):
            a = i * section_steps + j
            b = i * section_steps + (j + 1) % section_steps
            c = (i + 1) * section_steps + j
            d = (i + 1) * section_steps + (j + 1) % section_steps
            faces.append([a, b, d])
            faces.append([a, d, c])
    start_center = len(vertices)
    vertices.append(centers[0])
    end_center = len(vertices)
    vertices.append(centers[-1])
    for j in range(section_steps):
        faces.append([start_center, (j + 1) % section_steps, j])
        base = (count - 1) * section_steps
        faces.append([end_center, base + j, base + (j + 1) % section_steps])
    mesh = trimesh.Trimesh(vertices=np.array(vertices), faces=np.array(faces), process=True)
    mesh.fix_normals()
    if mesh.volume < 0.0:
        mesh.invert()
    return mesh


def revolve_profile(profile, radius_modifier=None, sections=96):
    profile = np.asarray(profile, dtype=float)
    count = len(profile)
    angles = np.linspace(0.0, 2.0 * np.pi, sections, endpoint=False)
    vertices = []
    for theta in angles:
        for radius, z in profile:
            radius = radius_modifier(radius, theta) if radius_modifier else radius
            vertices.append([radius * np.cos(theta), radius * np.sin(theta), z])
    faces = []
    for j in range(sections):
        j_next = (j + 1) % sections
        for i in range(count):
            i_next = (i + 1) % count
            a = j * count + i
            b = j * count + i_next
            c = j_next * count + i
            d = j_next * count + i_next
            faces.append([a, b, d])
            faces.append([a, d, c])
    mesh = trimesh.Trimesh(vertices=np.array(vertices), faces=np.array(faces), process=True)
    mesh.fix_normals()
    if mesh.volume < 0.0:
        mesh.invert()
    return mesh


def make_insert(body_d, body_l, bore_d):
    outer = body_d / 2.0
    inner = bore_d / 2.0
    height = body_l
    profile = [
        (inner, INSERT_CHAMFER_INNER),
        (inner + INSERT_CHAMFER_INNER, 0.0),
        (outer - INSERT_CHAMFER_OUTER, 0.0),
        (outer, INSERT_CHAMFER_OUTER),
        (outer, height - INSERT_CHAMFER_OUTER),
        (outer - INSERT_CHAMFER_OUTER, height),
        (inner + INSERT_CHAMFER_INNER, height),
        (inner, height - INSERT_CHAMFER_INNER),
    ]
    return revolve_profile(profile)


def make_screw(major_d, pitch, core_d, head_d, head_l, socket_af, socket_depth, length):
    shank = cyl(core_d / 2.0, length, length / 2.0, sections=48)
    head = cyl(head_d / 2.0, head_l, length + head_l / 2.0, sections=64)
    thread = helix_tube(major_d / 2.0 - 0.15, 0.15, pitch, length)
    mesh = trimesh.boolean.union([shank, head, thread], engine="manifold")
    socket = hexprism(socket_af, socket_depth + 0.1, length + head_l - socket_depth / 2.0)
    mesh = trimesh.boolean.difference([mesh, socket], engine="manifold")
    return mesh


def make_nut(across_flats, height, bore_d):
    mesh = hexprism(across_flats, height, height / 2.0, sections=6)
    bore = cyl(bore_d / 2.0, height + 2.0, height / 2.0, sections=48)
    mesh = trimesh.boolean.difference([mesh, bore], engine="manifold")
    return mesh


def make_spacer(inner_d, outer_d, height):
    mesh = cyl(outer_d / 2.0, height, height / 2.0, sections=64)
    bore = cyl(inner_d / 2.0, height + 2.0, height / 2.0, sections=48)
    return trimesh.boolean.difference([mesh, bore], engine="manifold")


def make_washer(outer_d, inner_d, thickness):
    mesh = cyl(outer_d / 2.0, thickness, thickness / 2.0, sections=64)
    bore = cyl(inner_d / 2.0, thickness + 2.0, thickness / 2.0, sections=48)
    return trimesh.boolean.difference([mesh, bore], engine="manifold")


def export(mesh, name, folder):
    path = OUT_DIR / folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    mesh.export(path)
    print(f"{folder}/{name}: watertight={mesh.is_watertight} volume={mesh.volume:.1f} mm3 mass_pla={mesh.volume * 1.24 / 1000.0:.2f} g")
    return path


def main():
    for size, (inner_d, outer_d) in SPACERS.items():
        for height in SPACER_HEIGHTS:
            export(make_spacer(inner_d, outer_d, height), f"spacer_m{size}_{height}mm.stl", "spacers")
    for size, (across_flats, height, bore_d) in NUTS.items():
        export(make_nut(across_flats, height, bore_d), f"m{size}_hex_nut.stl", "nuts")
    for size, (body_d, body_l, bore_d) in INSERTS.items():
        export(make_insert(body_d, body_l, bore_d), f"m{size}_heat_insert.stl", "heat_inserts")
    for size, params in SCREWS.items():
        for length in SCREW_LENGTHS:
            export(make_screw(*params, length), f"m{size}_screw_{length}mm.stl", "screws")
    for size, (outer_d, inner_d, thickness) in WASHERS.items():
        export(make_washer(outer_d, inner_d, thickness), f"m{size}_washer.stl", "washers")


if __name__ == "__main__":
    main()
