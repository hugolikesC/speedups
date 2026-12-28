# Cover selection for photo catalog status pages

A catalog export gives each shoot one page with five status columns. Each
column displays its first photo in catalog order or an empty placeholder.
The job selects the cover frames. Rendering thumbnails and writing pages
are outside its scope.

Each immutable row holds five integers in this order.

* Shoot number and frame number are positive. The pair identifies the photo.
* Review flag is 0 for undecided, −1 for rejected and 1 for selected.
* Current edit revision starts at 1.
* Last exported revision is zero for no export, otherwise a positive
  revision no greater than the current one.

A request is five times the shoot number plus the column number.
`project(row)` returns this same key. Columns 0 and 1 hold undecided and
rejected frames, regardless of earlier exports. Selected frames occupy
column 2 if never exported, 3 if edited since export and 4 if current.
For example, a selected photo from shoot 7 at revision 4 last exported at
revision 3 belongs to key 38.

`special(rows, requests)` builds a set of requested shoots, scans the
catalog once and records the first zero-based row index per status for
those shoots. The returned tuple follows request order, including repeats.
Missing keys return −1. Catalog order is authoritative even when shoots
are interleaved or frame numbers decrease. For N rows and Q requests the
expected cost is O(N + Q) with ordinary dictionary operations. The local
index holds up to five entries per requested shoot and expires on return.

`cases(seed)` generates synthetic catalogs in descending shoot order with
68–92 photos per shoot. The latest import awaits review. The generator makes
outstanding reviews and exports more likely on recent shoots. The ordinary
export covers all 10–13 shoots. The adverse export needs just the newest
three pages of a 19–21 shoot catalog, leaving most rows outside the report.
Both request every column, including empty ones.

Run `python3 -B check.py` here with Python 3.10 or later. It checks seeds
1 and 2 against separate per-column scans, then exercises reversed catalog
order, repeated keys, changed review flags, absent shoots and boundary
positions.
