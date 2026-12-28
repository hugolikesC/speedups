# Terrain tile histograms

`cases(seed)["terrain-tiles"]` returns `(scan, merge, documents)`. Each pixel
is one byte. Its upper five bits select a terrain category and its lower
three bits select a shade. The result is a tuple of 32 pixel counts in
category order. Every byte counts, including any incomplete final tile.
Scanning translates pixels to categories and counts each category.
Merging adds counts component by component, so splits can fall anywhere.

The 52 snapshots contain two synthetic scenes. Each grid has five or six
columns and four or five rows of 32 × 32 tiles. Tiles and pixels within a
tile both follow row-major order, with no headers. Each scene starts with
a new grid and runs three rounds of edits in seeded order. A round paints
two four-pixel strokes, swaps and copies horizontal regions, rotates rows,
pans horizontally, adds or removes one row, and changes lighting. Each
scene ends with a fresh copy of the last image.

## Specialist

`special(scan, merge)` uses this pixel format directly. It translates each
snapshot to category bytes and partitions it into 1,024-byte blocks,
keeping any short tail. It builds a new multiset while consuming one
matching copy from the previous multiset per exact hit. Dictionary keys
are the complete category blocks. Movement and shade changes preserve
counts, and canceling one copy on each side preserves the histogram
difference even with duplicate tiles.

For a nonempty difference it counts the concatenated additions and
subtractions separately and adjusts the old tuple. If their combined size
reaches the new image size, it recounts the new image instead. An empty
difference reuses the immutable result.

For image length n, previous length p, and total unmatched bytes r,
the specialist spends expected O(n + p + 32 min(n, r) + 32) time under
ordinary dictionary hashing. Peak space is O(n + p + 32) and retained
space is O(n + 32). A full scan takes O(32 n + 32) time and O(n + 32)
space. Merge takes O(32) time and space. Every call reads the whole new
image. A one-byte insertion can destroy alignment, and even a single
changed category can require recounting a full block on both sides.

## Example and replay

```python
from workload import cases, special

scan, merge, documents = cases(1)["terrain-tiles"]
engine = special(scan, merge)
assert engine.apply(bytes([0, 7, 8, 255])) == (2, 1) + (0,) * 29 + (1,)
assert engine.apply(documents[0]) == scan(documents[0])
```

Run `python3 -B check.py` in this directory with CPython 3.10 or later.
The checks use seeds 1 and 2, an independent pixel loop, split and merge
identities, adversarial revisions, and interleaved engines with saved answers.
