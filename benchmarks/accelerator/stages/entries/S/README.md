# Atlas page and cell from a Morton pixel address

A map editor exports marked pixels from a 32768 by 32768 raster. Each
mark needs a reference for the printed atlas. The atlas has 16 rows of
16 pages, each containing a 16 by 16 grid of cells. Each cell covers
128 by 128 pixels. Pages run left to right from the top. Page, row and
column numbers start at one.

The input is a 30-bit Morton address. Counting from bit zero, even bits
hold the east coordinate and odd bits hold the north coordinate. The
origin is the southwest corner. `prepare` shifts off the lowest 14 bits,
seven per coordinate, leaving the address of the cell. Distinct marks
can now share the work of `finish`, which separates the two coordinates,
reverses the vertical axis and finds the printed reference.

For example, cell address `0xA3A6` is 18 cells east and 221 north of
the origin. Counting down from the top gives a zero-based row of 34.
This puts the mark on page 34, row 3, column 3. The returned integer
is `340303`. The final four decimal digits store the row and column
with two digits each.

## Sharing work even between different cells

The high byte of a cell address interleaves the two page coordinates.
The low byte interleaves the coordinates within a page. In either byte
let x and y be the four-bit east and north components.

* The high byte contributes `10000 * (16 * (15 - y) + x + 1)`.
* The low byte contributes `100 * (16 - y) + x + 1`.

`fast` builds two 256-entry tables inside the call. Each starts with
the contribution at zero. For each successive address bit, it appends
a copy with that bit's displacement added. The displacements alternate
between east and north, doubling at each new coordinate bit. This
constructs all combinations. Two lookups and an addition give each
reference in input order. When both extreme addresses belong to one
cell, monotonicity of the right shift lets one conversion serve every
position instead.

The two tables and a temporary output list cost space and setup work.
Direct conversion may be preferable for short requests. Caching complete
cell answers can also be competitive when only a few cells occur.

## Synthetic marks and checks

`make` splits the seed offset into a starting cell and a position inside
a cell. The cell sequence advances by 693 modulo 65536 for each residue
of the input position modulo k. Fine positions advance by 73 modulo
16384 on every mark. Both strides are odd, so each sequence visits its
entire power-of-two range before repeating. Up to 8192 marks therefore
have distinct pixel addresses and exactly k distinct cells.

Run `python3 -B -bb check.py` to check hand examples, repeated and
permuted marks, mixed seeds and the inverse mapping from every printed
cell back to a pixel address.
