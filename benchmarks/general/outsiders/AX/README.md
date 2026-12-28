# Replaying landscape edits on a tile map

This application uses the **AX** `draft` operation as a raster editor. A
72 by 40 garden starts as a lawn crossed by two paths. Each cell is one
ASCII character. The symbols g, p, f and s represent grass, paths, flowers
and shrubs. Rows are contiguous without separators. Painting a rectangle
creates one version per horizontal strip, replacing exactly the affected
cells. Later strokes can partly cover earlier ones.

Version zero is the initial map. Each subsequent version names an earlier
parent and a replacement at a valid character offset. A request batch
returns a tuple of complete map strings in the requested order, including
duplicates. The entire immutable history and batch are available at once.

## Two uses

* **Ordinary.** A designer makes 12 to 15 groups of eight brush strokes.
  Every fourth stroke contributes a checkpoint. Sometimes the designer
  undoes one to three strokes and compares a new alternative with the
  previous design. The export includes the initial map. These are long
  evolving histories, with overlapping edits and intermediate versions
  requested alongside the new and abandoned branches.
* **Adverse.** A gallery shows 72 possible locations for a single
  rectangular flower bed. Each option starts from the original lawn
  and requires three to five strip edits. The gallery needs every final
  map. No intermediate map serves more than one request. Discovering
  shared paths adds work here.

## Specialist

`special` accepts ASCII draft histories, independent of map dimensions.
It walks parent links from the requests, stopping at the first already
visited version. It marks that junction and every requested version.
Since parents have smaller IDs, sorting the marks makes the starting
map of each segment available before rendering it. Every unmarked
interior version has just one child among the needed paths.

For a single edit the renderer splices strings directly. For longer
segments it copies the starting map into a byte array, applies strips
in chronological order and decodes the finished map once. Only marked
maps and the root persist during the call. A final lookup restores
request order.

For Q requests, A required edits, K nonroot marks, map length L and
P replaced characters across the required edits, expected work is
O(Q + A + K log(K + 1) + KL + P) with ordinary hash table costs.
Extra space is O(Q + A + (K + 1)L). The specialist pays for discovery,
sorting, encoding and decoding. Short histories or dense requests leave
little opportunity to avoid intermediate copies.

Run `python3 -B check.py /path/to/trial.py` to compare all four methods
with a cell-by-cell reference on both seeds and additional edge cases.
