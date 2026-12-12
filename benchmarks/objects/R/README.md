# Material preview scene

`records.cases(seed)["material-preview-scene"]` returns 144 fresh, flat dictionaries in shelf order. Each record describes a distinct object in a synthetic 3D material study. Every shelf has one editor-created and one library-sourced example of each primitive, shuffled using a private random generator.

Boxes, spheres, cylinders, cones, capsules and tori have different dimension fields. Each shape draws its primary dimension without replacement. Positions and axis-aligned bounds are integer millimetres. Each object pivots about the centre of its local bounding box, tilts about X and then spins about Z. Quarter turns keep the bounds exact by permuting the half-extents. Each object rests on its shelf within a 320 mm square cell.

Editor objects put geometry before placement and finish. Library objects put finish first and geometry last. A missing material is an explicit `None` and omits the roughness and `coat_µm` fields. An approved object is locked. Only objects in review carry a note. Material names and annotations exercise UTF-8, quotes, line breaks and backslashes.

## Reproduce

Run `python3 -B check.py` with Python 3.10 or later. The check transforms all eight local box corners independently, verifies dimensions and cell clearance, and checks field order, types, sizes and deterministic generation. It hashes the concatenated compact UTF-8 JSON objects in insertion order, with no separators between objects and no trailing newline.

| Seed | Fields | Bytes | Key sets changed | Shared keys reordered | Shared values changed |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 3,331 | 52,149 | 136 | 76 | 2,334 / 3,057 |
| 2 | 3,311 | 51,752 | 134 | 85 | 2,296 / 3,020 |

Each comparison covers 143 transitions between different objects. A reordering counts only the relative order of keys present on both sides. This measure can overlap a key-set change. Six transitions for seed 1 and nine for seed 2 reorder an unchanged key set. A shared value changes if its exact type or its value differs.

The records have 20–25 fields. This models modest object metadata with frequent changes. It does not cover nested meshes, arbitrary-angle rotations or repeated updates to a single object. The counts describe data volume and variation only.
