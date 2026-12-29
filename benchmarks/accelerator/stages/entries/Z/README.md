# SVG preview windows for a tiled drawing

A drawing viewer shows a small preview around each detail marker. A marker
has an exact location, but several nearby markers can open the same section
of the drawing. The result for each request is the four-number SVG
`viewBox` string giving the left edge, top edge, width and height.

The drawing is a square of side 2 to the power of 24, with the origin at
the upper left. Each digit in a marker address selects a quadrant of the
current square. Digits 0, 1, 2 and 3 mean upper left, upper right, lower
left and lower right respectively. After 24 digits the address locates a
single unit cell. A request appends an at sign and a two-digit preview
level from 01 through 24. Inputs must follow this ASCII format.

`prepare` takes the requested number of leading digits and encodes them as
the tile store's byte identifier. `finish` follows that path, halving the
side at each step and moving the origin for right or lower quadrants.
For example, a request beginning with `123` and ending in `@03` selects
column 5 and row 3 of an eight-by-eight grid, counting from zero. The
result is `10485760 6291456 2097152 2097152`. The remaining address
digits locate the marker inside that window.

## First-batch implementation

`fast` shares the parsed level, side and formatted dimensions across
requests at the same zoom. It looks up each section by its text prefix
before encoding it. Identical prefixes have identical lengths, so the key
also captures the level.

On a miss, two byte translations separate the horizontal and vertical
decisions. For `123`, they produce binary `101` and `011`. Early digits
select larger halves, so these are the column and row in order from most
to least significant bit. Multiplying by the final side gives exactly
the two offsets accumulated during the direct descent.

All lookups start empty for each batch. There are at most 24 level
entries, one saved string per distinct section and one result per input
in the original order. Repeated sections skip the geometry and formatting.
Even with distinct sections, translations and binary conversion handle
whole paths. Building tables and hashing prefixes can cost more than a
short descent, especially in small batches with little sharing.

## Synthetic requests

For position i, the residue of i modulo k and the seed determine the
level and section. Generated levels range from 8 through 17. At equal
levels the odd section stride gives different residues different prefixes
because the modulus is a power of four with at least 65536 possibilities.
Different levels give different prefix lengths. The last seven digits of
every marker lie below its section. Their odd stride cycles over 16384
cells, so up to 8192 positions remain distinct even within one section.
