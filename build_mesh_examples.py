"""Build the Trail Dog, an original connected mesh fixture."""

import argparse
from collections import defaultdict
from math import cos, radians, sin
from pathlib import Path

from build_assets import center, cross, dot, number, points_attr, subtract, unit

OUTPUT = Path(__file__).resolve().parent / "assets" / "mesh-examples" / "trail-dog"
PALETTE = {
    "coat": (178, 103, 59),
    "ear": (112, 59, 39),
    "muzzle": (211, 151, 103),
    "nose": (63, 45, 40),
    "eye": (49, 38, 35),
    "leg": (163, 89, 51),
    "tail": (163, 89, 51),
}


def section(x, half_width, bottom, top, corner):
    """Return a clockwise chamfered cross-section in the YZ plane."""
    width = half_width
    inset = width * 0.58
    return [(x, y, z) for y, z in (
        (-inset, top), (inset, top), (width, top - corner), (width, bottom + corner),
        (inset, bottom), (-inset, bottom), (-width, bottom + corner), (-width, top - corner),
    )]


def dog_mesh():
    vertices, faces = [], {}

    def add_ring(points):
        start = len(vertices)
        vertices.extend(points)
        return tuple(range(start, len(vertices)))

    def bridge(base, tip, label, material):
        for i, a in enumerate(base):
            j = (i + 1) % len(base)
            faces[f"{label}-{i}"] = ((a, base[j], tip[j], tip[i]), material)

    def extend(key, points, label, material):
        base, _ = faces.pop(key)
        tip = add_ring(points)
        bridge(base, tip, label, material)
        faces[key] = (tip, material)

    rings = [add_ring(section(*parameters)) for parameters in (
        (-33, 8, 28, 47, 4),
        (-20, 11, 27, 53, 6),
        (-5, 9.5, 31, 51, 5),
        (9, 11.5, 25, 53, 5),
        (22, 10, 28, 56, 5),
        (30, 8, 40, 66, 5),
        (40, 9, 45, 69, 5),
        (47, 6.2, 47, 59, 3.5),
        (57, 4.8, 47, 55, 2.6),
    )]
    faces["rump"] = (rings[0], "coat")
    for station, (back, front) in enumerate(zip(rings, rings[1:])):
        # These sections run toward +X, so reverse each loop for outward winding.
        bridge(back[::-1], front[::-1], f"station-{station}",
               "muzzle" if station >= 7 else "coat")
    faces["nose"] = (rings[-1][::-1], "nose")

    # With reversed section loops, slots 1 and 3 are the lower diagonal sides.
    for station, stride in ((0, -2), (3, 3)):
        for side in (1, 3):
            key = f"station-{station}-{side}"
            px, py, _ = center([vertices[index] for index in faces[key][0]])
            for joint, x_shift, y_shift, height, x_scale, y_scale in (
                ("ankle", stride, 0.4, 6, 0.48, 0.83),
                ("paw", stride + 2, 0.7, 0, 1.45, 1.2),
            ):
                points = [vertices[index] for index in faces[key][0]]
                cx, cy, _ = center(points)
                y_offset = y_shift if py > 0 else -y_shift
                extend(key, [(px + x_shift + (x - cx) * x_scale,
                              py + y_offset + (y - cy) * y_scale, height)
                             for x, y, _ in points], f"leg-{station}-{side}-{joint}", "leg")

    # Two ears grow out of the upper angled faces of the head.
    for side in (5, 7):
        key = f"station-5-{side}"
        points = [vertices[index] for index in faces[key][0]]
        cx, cy, _ = center(points)
        sign = 1 if cy > 0 else -1
        extend(key, [(cx - 3 + (x - cx) * 0.54,
                      cy + sign * 2 + (y - cy) * 0.64, 75 + (x - cx) * 0.43)
                     for x, y, _ in points], f"ear-{side}-base", "ear")
        points = [vertices[index] for index in faces[key][0]]
        cx, cy, cz = center(points)
        extend(key, [(cx - 2 + (x - cx) * 0.28,
                      cy + sign * 2 + (y - cy) * 0.35, 81 + (z - cz) * 0.30)
                     for x, y, z in points], f"ear-{side}-tip", "ear")

    # Inset the colored eye patches into the same surface mesh.
    for side in (4, 0):
        key = f"station-6-{side}"
        points = [vertices[index] for index in faces[key][0]]
        middle = center(points)
        extend(key, [tuple(0.70 * a + 0.30 * b for a, b in zip(middle, point))
                     for point in points], f"eye-{side}-surround", "coat")
        faces[key] = (faces[key][0], "eye")

    # Inset the tail root into the rear cap, then loft three tapering sections.
    for label, params in (
        ("tail-root", (-33, 2.6, 38, 44, 1.3)),
        ("tail-rise", (-41, 2.8, 45, 51, 1.4)),
        ("tail-bend", (-49, 2.0, 53, 58, 1.0)),
        ("tail-tip", (-56, 0.85, 55, 57.4, 0.5)),
    ):
        extend("rump", section(*params), label, "coat" if label == "tail-root" else "tail")

    triangles = []
    for polygon, material in faces.values():
        triangles.extend(((polygon[0], b, c), material)
                         for b, c in zip(polygon[1:], polygon[2:]))
    return vertices, triangles


def verify(vertices, triangles):
    edges = defaultdict(list)
    adjacency = defaultdict(set)
    volume = 0
    for face_index, ((a, b, c), _) in enumerate(triangles):
        va, vb, vc = (vertices[index] for index in (a, b, c))
        normal = cross(subtract(vb, va), subtract(vc, va))
        if dot(normal, normal) <= 1e-8:
            raise ValueError("Degenerate triangle")
        volume += dot(va, cross(vb, vc)) / 6
        for start, end in ((a, b), (b, c), (c, a)):
            edges[tuple(sorted((start, end)))].append((face_index, start, end))
    for edge, members in edges.items():
        if len(members) != 2 or members[0][1:] != members[1][1:][::-1]:
            raise ValueError(f"Open or inconsistently wound edge {edge}")
        first, second = (member[0] for member in members)
        adjacency[first].add(second)
        adjacency[second].add(first)
    reached, pending = {0}, [0]
    while pending:
        for neighbor in adjacency[pending.pop()] - reached:
            reached.add(neighbor)
            pending.append(neighbor)
    if len(reached) != len(triangles) or volume <= 0:
        raise ValueError("Expected one outward-facing shell")
    if len(vertices) - len(edges) + len(triangles) != 2:
        raise ValueError("Expected a closed genus-zero surface")


def obj(vertices, triangles):
    lines = ["# Paper Model Studio / Trail Dog. Millimeters, Z up.",
             "mtllib trail-dog.mtl", "o trail_dog"]
    lines.extend("v " + " ".join(map(number, vertex)) for vertex in vertices)
    for material in PALETTE:
        lines.append("usemtl " + material)
        lines.extend(f"f {a + 1} {b + 1} {c + 1}" for (a, b, c), color in triangles if color == material)
    return "\n".join(lines) + "\n"


def material_file():
    return "\n\n".join(f"newmtl {name}\nKd " + " ".join(number(value / 255) for value in color)
                       for name, color in PALETTE.items()) + "\n"


def svg(vertices, triangles, yaw, pitch):
    yaw, pitch = radians(yaw), radians(pitch)
    right = (cos(yaw), sin(yaw), 0)
    flat = (sin(yaw), -cos(yaw), 0)
    camera = (flat[0] * cos(pitch), flat[1] * cos(pitch), sin(pitch))
    up = (-flat[0] * sin(pitch), -flat[1] * sin(pitch), cos(pitch))
    light = unit((0.2, -0.55, 0.9))
    visible = []
    for indices, material in triangles:
        points = [vertices[index] for index in indices]
        normal = unit(cross(subtract(points[1], points[0]), subtract(points[2], points[0])))
        if dot(normal, camera) <= 0:
            continue
        shade = 0.74 + 0.26 * max(0, dot(normal, light))
        fill = "#" + "".join(f"{round(shade * value):02x}" for value in PALETTE[material])
        polygon = [(dot(point, right), -dot(point, up)) for point in points]
        visible.append((dot(center(points), camera), fill, polygon))
    xs, ys = zip(*(point for _, _, polygon in visible for point in polygon))
    bounds = (min(xs) - 5, min(ys) - 5, max(xs) - min(xs) + 10, max(ys) - min(ys) + 10)
    layers = "\n".join(f'  <polygon fill="{fill}" stroke="{fill}" stroke-width=".13" points="{points_attr(points)}"/>'
                       for _, fill, points in sorted(visible, key=lambda entry: entry[0]))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join(map(number, bounds))}" role="img">\n'
            f'  <title>Trail Dog mesh</title>\n{layers}\n</svg>\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    vertices, triangles = dog_mesh()
    verify(vertices, triangles)
    files = {
        "trail-dog.obj": obj(vertices, triangles),
        "trail-dog.mtl": material_file(),
        "profile.svg": svg(vertices, triangles, 0, 4),
        "three-quarter.svg": svg(vertices, triangles, 23, 14),
    }
    for name, content in files.items():
        path = OUTPUT / name
        if args.check:
            if not path.is_file() or path.read_bytes() != content.encode():
                parser.exit(1, f"Regenerate {path}\n")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content.encode())
    print(f"Trail Dog: {len(vertices)} vertices, {len(triangles)} triangles, one closed shell")


if __name__ == "__main__":
    main()
