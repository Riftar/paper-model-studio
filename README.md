# Paper Model Studio

An offline papercraft starter kit for building tabletop terrain from cardstock. Open `index.html` in a browser to see the catalog, access the files, or run the fold demo. Everything needed for viewing is in this repository.

| Model | Assembled size | Paper pattern | 3D file |
| --- | --- | --- | --- |
| Supply crate | 40 × 40 × 40 mm | [A4 SVG](assets/patterns/supply-crate.svg) | [OBJ](assets/models/supply-crate.obj) |
| Gabled workshop | 40 × 48 × 46 mm | [A4 SVG](assets/patterns/gabled-workshop.svg) | [OBJ](assets/models/gabled-workshop.obj) |
| Hexagonal lookout | 48 × 41.57 × 58 mm | [A4 SVG](assets/patterns/hex-lookout.svg) | [OBJ](assets/models/hex-lookout.obj) |

## Assemble a model

Print the SVG on A4 at 100% or Actual Size and disable Fit to Page. Measure the calibration bar before cutting. It should be 50 mm long. Cut along the solid lines, score the dashed lines, and fold the glue tabs inward. Glue each tab behind the edge with the matching letter. Each sheet includes the assembly order.

The interactive demo covers the crate and workshop. The three OBJ files describe the assembled surfaces and can be imported into a 3D editor. Their coordinates are in millimeters with Z up. OBJ stores unitless coordinates, so use a millimeter import scale for accurate size.

The files model ideal folded surfaces. Cardstock thickness and glue clearance have yet to be checked with a physical build.

## Irregular mesh fixture

[Trail Dog](assets/mesh-examples/trail-dog/README.md) has a single continuous surface, with four legs, two pointed ears, a muzzle, and a tapered tail. The fixture includes the [OBJ](assets/mesh-examples/trail-dog/trail-dog.obj), [materials](assets/mesh-examples/trail-dog/trail-dog.mtl), two geometry previews, and a generated photo-style reference. It is a mesh input for the future unfolding engine.

## Regenerate the files

The Python standard library is sufficient. Both the SVG nets and OBJ meshes come from the same face geometry. The builder unfolds each face around its selected hinge and places one glue tab at every cut seam.

```sh
python3 build_assets.py
python3 build_assets.py --check
python3 build_mesh_examples.py
python3 build_mesh_examples.py --check
python3 -m unittest discover -s tests
```

## Artwork

[Terrain concept artwork](assets/terrain-concept.png) was made with the built-in image generation tool. The cutting templates use flat panel colors and assembly markings.

<details>
<summary>Image generation prompt</summary>

Use case: product-mockup. Asset: landscape 3:2 catalog hero for an offline papercraft toolkit. Create a studio photograph of exactly three visibly handmade folded paper tabletop terrain models, arranged left to right across a pale sage worktop: a small square 40 mm olive paper supply crate with printed wood slat detail, a 40 by 48 mm footprint and 46 mm tall cream gabled workshop with a terracotta roof pitched 45 degrees and printed door details, and a 58 mm tall hexagonal lookout tower with six blue-gray vertical walls and a flat hexagonal top. The tower has a plain hexagonal prism silhouette, no parapets or overhangs. Three-quarter camera view from slightly above, show the facets of each model, neat folded edges, matte cardstock fibers, soft directional daylight, subtle shadows, clean muted colors. Keep the scene tightly composed with all three models clearly displayed side by side and some breathing room. This is illustrative concept artwork, avoid technical net diagrams, writing, typography, rulers, logos, people, hands, tools and extra models.

</details>
