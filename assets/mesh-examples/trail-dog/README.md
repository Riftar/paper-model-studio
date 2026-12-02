# Trail Dog

Trail Dog is an original, irregular mesh for testing an OBJ importer and papercraft unfolding engine. The body, paws, ears, muzzle, and tail share vertices along their joins. There is one closed triangulated shell with 160 vertices and 316 faces.

- [OBJ mesh](trail-dog.obj) and [materials](trail-dog.mtl). Keep both in the same directory for the colors to load. The coordinates are in millimeters with Z up.
- [Profile](profile.svg) and [three-quarter view](three-quarter.svg), both projected directly from the mesh.
- [Generated photo-style reference](reference.jpg), based on the mesh previews and suitable as example input. It is an illustration of the shape, so use the OBJ for exact dimensions.

The narrow ear tips, re-entrant angles at the legs and belly, and small tail shaft make this a challenging unfolding fixture. Printable nets and fold verification for this model are future geometry-engine work.

Rebuild and verify the deterministic geometry with Python's standard library.

```sh
python3 build_mesh_examples.py
python3 build_mesh_examples.py --check
```

## Photo prompt

The built-in image generation tool used the profile and three-quarter mesh previews with this prompt.

Create one photorealistic studio reference photo of a small hand-carved faceted wooden dog figurine, using the supplied two-view technical rendering as an exact shape guide. Show ONE dog, nose facing right, at the same three-quarter angle as the right panel. Match its angular continuous body, two tall backwards-tilted pointed ears, long narrow blunt tan muzzle ending in a dark nose, compact angular torso, four short polygonal legs with squared paws, and a thin tail bent diagonally up to the left. Use the same toasted ochre body, darker ears and tiny dark eyes. Preserve the proportions, angular plans, overall angular silhouette and raised tail. The model is a single sculpted wooden object. Matte sparse visible wood grain, studio tabletop, light warm gray background, soft directional light, the entire figurine with breathing room. No cuts, seams, other objects, stand, frame, lines, captions, lights in shot, brand, or watermark.
