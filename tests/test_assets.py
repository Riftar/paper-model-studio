from collections import Counter, defaultdict
from itertools import combinations
from math import dist, sqrt
from pathlib import Path
from unittest import TestCase
from xml.etree import ElementTree

from build_assets import MODELS, cross, dot, net_layout, overlaps, subtract


ASSETS = Path(__file__).resolve().parents[1] / "assets"
SVG = {"svg": "http://www.w3.org/2000/svg"}
EXPECTED = {
    "supply-crate": ((40, 40, 40), 5, 7, 64000),
    "gabled-workshop": ((40, 48, 46), 6, 9, 69120),
    "hex-lookout": ((48, 24 * sqrt(3), 58), 7, 11, 864 * sqrt(3) * 58),
}


class AssetTests(TestCase):
    def test_net_preserves_face_sizes_and_hinges(self):
        for model in MODELS:
            with self.subTest(model=model.slug):
                flat, hinges, seams, tabs = net_layout(model)
                _, hinge_count, seam_count, _ = EXPECTED[model.slug]
                self.assertEqual(len(hinges), hinge_count)
                self.assertEqual(len(seams), seam_count)
                self.assertEqual(len(tabs), seam_count)
                for face in flat:
                    for a, b in combinations(face, 2):
                        self.assertAlmostEqual(dist(face[a], face[b]),
                                               dist(model.vertices[a], model.vertices[b]))
                for (first, a, b), (second, _, _) in hinges:
                    for vertex in (a, b):
                        self.assertLess(dist(flat[first][vertex], flat[second][vertex]), 1e-7)
                polygons = [tuple(face.values()) for face in flat] + [tab for _, tab in tabs]
                self.assertFalse(any(overlaps(a, b) for a, b in combinations(polygons, 2)))

    def test_printed_sheet_has_paired_labels_and_a4_dimensions(self):
        for model in MODELS:
            with self.subTest(model=model.slug):
                sheet = ElementTree.parse(ASSETS / "patterns" / f"{model.slug}.svg").getroot()
                self.assertEqual((sheet.get("width"), sheet.get("height")), ("210mm", "297mm"))
                self.assertEqual(sheet.get("viewBox"), "0 0 210 297")
                expected_seams = EXPECTED[model.slug][2]
                expected_labels = {chr(ord("A") + index): 2 for index in range(expected_seams)}
                seam_labels = sheet.findall("svg:text[@class='seam']", SVG)
                self.assertEqual(Counter(label.text for label in seam_labels), expected_labels)
                self.assertEqual(len(sheet.findall("svg:polyline[@class='cut']", SVG)),
                                 2 * expected_seams)
                self.assertEqual(len(sheet.findall("svg:polyline[@class='fold']", SVG)),
                                 EXPECTED[model.slug][1] + expected_seams)
                for polygon in sheet.findall("svg:polygon", SVG):
                    for pair in polygon.attrib["points"].split():
                        x, y = map(float, pair.split(","))
                        self.assertTrue(12 <= x <= 198 and 45 <= y <= 238, (x, y))
                self.assertIsNotNone(sheet.find("svg:path[@d='M13 282v-3h50v3']", SVG))

    def test_exported_obj_is_closed_with_expected_size_and_volume(self):
        for model in MODELS:
            with self.subTest(model=model.slug):
                vertices, triangles = [], []
                file = ASSETS / "models" / f"{model.slug}.obj"
                for line in file.read_text().splitlines():
                    kind, *values = line.split()
                    if kind == "v":
                        vertices.append(tuple(map(float, values)))
                    if kind == "f":
                        triangles.append(tuple(int(value) - 1 for value in values))
                self.assertEqual(len(vertices), len(model.vertices))
                expected_size, _, _, expected_volume = EXPECTED[model.slug]
                for coordinates, size in zip(zip(*vertices), expected_size):
                    self.assertAlmostEqual(max(coordinates) - min(coordinates), size, delta=0.00002)
                edges = defaultdict(list)
                volume = 0
                for a, b, c in triangles:
                    for start, end in ((a, b), (b, c), (c, a)):
                        edges[tuple(sorted((start, end)))].append((start, end))
                    va, vb, vc = (vertices[index] for index in (a, b, c))
                    normal = cross(subtract(vb, va), subtract(vc, va))
                    self.assertGreater(dot(normal, normal), 0)
                    volume += dot(va, cross(vb, vc)) / 6
                for directions in edges.values():
                    self.assertEqual(len(directions), 2)
                    self.assertEqual(directions[0], directions[1][::-1])
                self.assertEqual(len(vertices) - len(edges) + len(triangles), 2)
                self.assertAlmostEqual(volume, expected_volume, delta=0.03)
