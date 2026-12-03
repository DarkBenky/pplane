import trimesh
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = REPO_ROOT / "models" / "reference" / "objects"
CUBE_SIZES = [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 10.0, 20.0, 25.0, 50.0, 75.0, 100.0]
CYLINDER_SIZES = [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 10.0, 20.0, 25.0, 50.0, 75.0, 100.0]


def write_cube(size):
    mesh = trimesh.creation.box(extents=[size, size, size])
    mesh.fix_normals()
    return mesh


def write_cylinder(size):
    mesh = trimesh.creation.cylinder(radius=size / 2.0, height=size, sections=64)
    mesh.fix_normals()
    return mesh


def main():
    for size in CUBE_SIZES:
        mesh = write_cube(size)
        mesh.export(OUT_DIR / "cube" / f"cube_{size:g}mm.stl")
    for size in CYLINDER_SIZES:
        mesh = write_cylinder(size)
        mesh.export(OUT_DIR / "cylinder" / f"cylinder_{size:g}mm.stl")


if __name__ == "__main__":
    main()
