# Restyling a town map without relocating buildings

This application uses the `proof` operation from trial BS. Each byte is
a tile in a fixed grid. Lowercase ASCII letters encode ground cover,
uppercase letters encode roofs, and punctuation marks streets. A designer
imports a second plan to try its materials while keeping the original
building footprints and street layout.

An input is a pair containing the operation and a tuple of horizontal
rows. Each row contains the old bytes, proposed bytes, a byte mask and
`None`. The three strings have equal length. A mask byte of one allows
a replacement only within the same letter class. Zero locks the cell.
For example, proposing `mTgs` over `gH-S` with every cell enabled yields
`mT-S`. The street stays in place and the last roof rejects ground cover.
The result is a tuple of complete byte strings in top-to-bottom order.

## Paired workloads

Each seed generates two town plans of the same size, 128–176 columns by
48–64 rows. Lot dimensions, ground cover, roof styles and building extents
vary. Proposals come from another complete plan, so even cells outside
the selected region can differ. This produces spatially correlated edits
and conflicts between classes, unlike occasional character corrections.

* In the ordinary job a continuous brush stroke follows a wandering path.
  It enables 15–29 consecutive cells per interior row.
* In the adverse job the designer applies the same proposal to the entire
  interior. Only the outer border stays locked. Screening changed cells
  can leave many individual decisions to process.

Both jobs use identical old and proposed bytes for a given seed. Only the
mask changes. The import cannot change a ground tile into a building,
move a street, insert cells or enforce rules about neighboring tiles.

## Specialist

The specialist builds a byte translation table on each call. It maps
uppercase letters to 1, lowercase letters to 2 and everything else to 0.
A bitwise AND of the two translated rows retains a bit exactly where
the classes agree on a letter. Combining that value with a copy shifted
right by one folds both class bits into the low bit. Intersecting with
the zero-or-one gate discards all other bits, including any shifted in
from an adjacent byte.

Multiplying the remaining integer by 255 expands each enabled byte to
eight one bits without a carry. These masks select the proposed bytes
and preserve the other old bytes. Fixed-width little-endian conversion
preserves row length and zero bytes. Work is linear in the input size.
Scratch storage scales with the widest row, plus one reference per row
while assembling the tuple. Conversions and translations can be wasteful
for short rows or isolated edits.
The specialist also accepts the two numerical operations using direct
tests at enabled positions.

Run `python3 -B check.py path/to/trial.py` on Python 3.10 or later.
The checks compare all four solvers with a separate scalar reference
on seeds 1 and 2, all ASCII byte pairs and additional boundary cases.
