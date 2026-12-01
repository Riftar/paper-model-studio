"""Build the A4 nets and assembled models from the same source geometry."""

from collections import defaultdict
from dataclasses import dataclass
from html import escape
from itertools import combinations
from math import cos, dist, pi, sin, sqrt
from pathlib import Path
import argparse

ROOT = Path(__file__).resolve().parent
EPSILON = 1e-7
PAGE = (210, 297)


@dataclass(frozen=True)
class Model:
    slug: str
    title: str
    vertices: tuple
    faces: tuple
    names: tuple
    parents: tuple
    colors: tuple
    assembly: str


def prism(ring, height):
    count = len(ring)
    vertices = tuple((x, y, z) for z in (0, height) for x, y in ring)
    walls = tuple((i, j, count + j, count + i)
                  for i in range(count) for j in ((i + 1) % count,))
    return vertices, (tuple(reversed(range(count))), *walls, tuple(range(count, count * 2)))


def rectangle(half_width, half_depth):
    return ((-half_width, -half_depth), (half_width, -half_depth),
            (half_width, half_depth), (-half_width, half_depth))


CRATE_VERTICES, CRATE_FACES = prism(rectangle(20, 20), 40)
HOUSE_EAVES, _ = prism(rectangle(20, 24), 26)
TOWER_RING = tuple((24 * cos(i * pi / 3), 24 * sin(i * pi / 3)) for i in range(6))
TOWER_VERTICES, TOWER_FACES = prism(TOWER_RING, 58)

MODELS = (
    Model("supply-crate", "Supply crate", CRATE_VERTICES, CRATE_FACES,
          ("Base", "Front", "Right", "Back", "Left", "Lid"),
          (None, 0, 0, 0, 0, 2), ("#e2e7d2",) * 6,
          "Raise the four walls, glue the corners, and close the lid last."),
    Model("gabled-workshop", "Gabled workshop", (*HOUSE_EAVES, (0, -24, 46), (0, 24, 46)),
          (CRATE_FACES[0], (0, 1, 5, 8, 4), (1, 2, 6, 5), (2, 3, 7, 9, 6),
           (3, 0, 4, 7), (5, 6, 9, 8), (7, 4, 8, 9)),
          ("Base", "Front gable", "Right wall", "Back gable", "Left wall", "Right roof", "Left roof"),
          (None, 0, 0, 0, 0, 2, 4), ("#f6edd7",) * 5 + ("#efd0bc",) * 2,
          "Raise the gables and side walls. Glue the corners, then close the roof at the ridge."),
    Model("hex-lookout", "Hexagonal lookout", TOWER_VERTICES, TOWER_FACES,
          ("Base", "Wall 1", "Wall 2", "Wall 3", "Wall 4", "Wall 5", "Wall 6", "Top"),
          (1, None, 1, 2, 3, 4, 5, 4), ("#dce7ef",) * 8,
          "Wrap the wall strip and glue its vertical seam. Close the base and top last."),
)


def subtract(a, b):
    return tuple(x - y for x, y in zip(a, b))


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return (y * w - z * v, z * u - x * w, x * v - y * u)


def unit(vector):
    length = sqrt(dot(vector, vector))
    return tuple(value / length for value in vector)


def center(points):
    return tuple(sum(axis) / len(points) for axis in zip(*points))


def sides(polygon):
    return zip(polygon, (*polygon[1:], polygon[0]))


def mesh_edges(model):
    edges = defaultdict(list)
    for index, face in enumerate(model.faces):
        for a, b in sides(face):
            edges[tuple(sorted((a, b)))].append((index, a, b))
    for pair in edges.values():
        if len(pair) != 2 or pair[0][1:] != pair[1][1:][::-1]:
            raise ValueError(f"{model.slug} has an open or inconsistently wound edge")
    return edges


def unfold(model, edges):
    # Glue-free hinges form a tree. Put each child on the outward side of its
    # shared edge by projecting its 3D vertices onto that edge and its face.
    flat = {}

    def place(index):
        if index in flat:
            return flat[index]
        face = model.faces[index]
        parent = model.parents[index]
        if parent is None:
            a, b = face[:2]
            origin, direction = (0, 0), (1, 0)
        else:
            parent_flat = place(parent)
            join = [own[1:] for pair in edges.values() for own, other in (pair, pair[::-1])
                    if own[0] == index and other[0] == parent]
            if len(join) != 1:
                raise ValueError(f"{model.slug} has a hinge without a unique shared edge")
            a, b = join[0]
            origin = parent_flat[a]
            direction = unit(subtract(parent_flat[b], origin))

        vertices = model.vertices
        normal = unit(cross(subtract(vertices[face[1]], vertices[face[0]]),
                            subtract(vertices[face[2]], vertices[face[0]])))
        axis = unit(subtract(vertices[b], vertices[a]))
        inward = cross(normal, axis)
        dx, dy = direction
        polygon = {}
        for vertex in face:
            relative = subtract(vertices[vertex], vertices[a])
            along, across = dot(relative, axis), dot(relative, inward)
            polygon[vertex] = (origin[0] + dx * along - dy * across,
                               origin[1] + dy * along + dx * across)
        flat[index] = polygon
        return polygon

    return [place(index) for index in range(len(model.faces))]


def overlaps(first, second):
    # Two convex polygons may touch at an edge or point in a printable net.
    for polygon in (first, second):
        for a, b in sides(polygon):
            dx, dy = unit(subtract(b, a))
            axis = (-dy, dx)
            left = [dot(point, axis) for point in first]
            right = [dot(point, axis) for point in second]
            if min(max(left), max(right)) - max(min(left), min(right)) <= EPSILON:
                return False
    return True


def glue_tab(start, end, depth):
    dx, dy = unit(subtract(end, start))
    length = dist(start, end)
    inset = min(2.5, length / 8)
    taper = min(depth * 0.55, length / 5)

    def point(along, outward=0):
        return (start[0] + dx * along + dy * outward,
                start[1] + dy * along - dx * outward)

    return (point(inset), point(inset + taper, depth),
            point(length - inset - taper, depth), point(length - inset))


def net_layout(model):
    edges = mesh_edges(model)
    flat = unfold(model, edges)
    panels = [tuple(polygon.values()) for polygon in flat]
    if any(overlaps(a, b) for a, b in combinations(panels, 2)):
        raise ValueError(f"{model.slug} has overlapping panels")

    hinges, seams = [], []
    for pair in edges.values():
        (first, *_), (second, *_) = pair
        joined = model.parents[first] == second or model.parents[second] == first
        (hinges if joined else seams).append(pair)

    # Choose a side of each seam that can carry a tab without overlapping the net.
    candidates = []
    for pair in seams:
        options = []
        for depth in (7, 5, 3):
            for position, (face, a, b) in enumerate(pair):
                polygon = glue_tab(flat[face][a], flat[face][b], depth)
                if not any(overlaps(polygon, panel) for panel in panels):
                    options.append((position, polygon))
        candidates.append(options)

    def choose(index, placed):
        if index == len(candidates):
            return placed
        for position, polygon in candidates[index]:
            if all(not overlaps(polygon, tab) for _, tab in placed):
                result = choose(index + 1, [*placed, (position, polygon)])
                if result is not None:
                    return result
        return None

    tabs = choose(0, [])
    if tabs is None:
        raise ValueError(f"{model.slug} has no non-overlapping tab layout")
    return flat, hinges, seams, tabs


def number(value):
    return f"{value:.5f}".rstrip("0").rstrip(".") if abs(value) >= 0.000005 else "0"


def points_attr(points):
    return " ".join(",".join(map(number, point)) for point in points)


def svg_net(model):
    flat, hinges, seams, tabs = net_layout(model)
    all_points = [point for panel in flat for point in panel.values()]
    all_points += [point for _, tab in tabs for point in tab]
    x_values, y_values = zip(*all_points)
    span_x, span_y = max(x_values) - min(x_values), max(y_values) - min(y_values)
    rotate = span_x > PAGE[0] - 24
    if rotate:
        span_x, span_y = span_y, span_x
    if span_x > PAGE[0] - 24 or span_y > 192:
        raise ValueError(f"{model.slug} exceeds a single A4 sheet")
    cx = (min(x_values) + max(x_values)) / 2
    cy = (min(y_values) + max(y_values)) / 2

    def page(point):
        x, y = subtract(point, (cx, cy))
        return (PAGE[0] / 2 + (y if rotate else x), 141.5 + (x if rotate else -y))

    elements = []

    def line(points, kind):
        elements.append(f'<polyline class="{kind}" points="{points_attr(map(page, points))}"/>')

    def polygon(points, color):
        elements.append(f'<polygon fill="{color}" points="{points_attr(map(page, points))}"/>')

    def label(at, value, style="label"):
        x, y = page(at)
        elements.append(f'<text class="{style}" x="{number(x)}" y="{number(y)}">{escape(value)}</text>')

    for face, color in zip(flat, model.colors):
        polygon(face.values(), color)
    for _, tab in tabs:
        polygon(tab, "#f3f3ed")
    for ((face, a, b), _) in hinges:
        line((flat[face][a], flat[face][b]), "fold")
    for index, (pair, (owner, tab)) in enumerate(zip(seams, tabs)):
        mark = chr(ord("A") + index)
        for position, (face, a, b) in enumerate(pair):
            start, end = flat[face][a], flat[face][b]
            if position == owner:
                line((start, *tab, end), "cut")
                line((tab[0], tab[-1]), "fold")
                label(center(tab), mark, "seam")
            else:
                line((start, end), "cut")
                midpoint = center((start, end))
                dx, dy = unit(subtract(end, start))
                label((midpoint[0] - dy * 3.5, midpoint[1] + dx * 3.5), mark, "seam")
    for face, name in zip(flat, model.names):
        label(center(face.values()), name)
    content = "\n  ".join(elements)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">
  <title>{escape(model.title)} · A4 cut and fold pattern</title>
  <style>
    text {{ font-family: system-ui, sans-serif; fill: #202d29; }}
    .label, .seam {{ font-size: 2.5px; text-anchor: middle; dominant-baseline: central; }}
    .seam {{ font-weight: bold; }}
    .cut, .fold {{ fill: none; stroke: #202d29; stroke-width: .35; stroke-linejoin: round; }}
    .fold {{ stroke-dasharray: 1.5 1.1; }}
  </style>
  <rect width="210" height="297" fill="white"/>
  <text x="13" y="17" font-size="3">PAPER MODEL STUDIO</text>
  <text x="13" y="29" font-size="8" font-weight="bold">{escape(model.title)}</text>
  <text x="13" y="37" font-size="3.2">A4 · Print at 100% and check the scale bar.</text>
  {content}
  <path class="cut" d="M13 251h10"/>
  <text x="26" y="252" font-size="3.3">Cut</text>
  <path class="fold" d="M49 251h10"/>
  <text x="62" y="252" font-size="3.3">Score and fold</text>
  <text x="113" y="252" font-size="3.3">Match each glue tab to its letter.</text>
  <text x="13" y="265" font-size="3.3">{escape(model.assembly)}</text>
  <path class="cut" d="M13 282v-3h50v3"/>
  <text x="67" y="280.5" font-size="3">50 mm</text>
</svg>
'''


def obj_mesh(model):
    lines = ["# Paper Model Studio. Coordinates in millimeters, Z up.",
             f"o {model.slug.replace('-', '_')}"]
    lines.extend("v " + " ".join(map(number, vertex)) for vertex in model.vertices)
    for name, face in zip(model.names, model.faces):
        lines.append("g " + name.lower().replace(" ", "_"))
        lines.extend(f"f {face[0] + 1} {a + 1} {b + 1}"
                     for a, b in zip(face[1:], face[2:]))
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if generated files have changed")
    args = parser.parse_args()
    mismatches = []
    for model in MODELS:
        for folder, extension, content in (("patterns", "svg", svg_net(model)),
                                           ("models", "obj", obj_mesh(model))):
            target = ROOT / "assets" / folder / f"{model.slug}.{extension}"
            expected = content.encode("utf-8")
            if args.check:
                if not target.is_file() or target.read_bytes() != expected:
                    mismatches.append(target.relative_to(ROOT))
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(expected)
    if mismatches:
        parser.exit(1, "Regenerate files: " + ", ".join(map(str, mismatches)) + "\n")


if __name__ == "__main__":
    main()
