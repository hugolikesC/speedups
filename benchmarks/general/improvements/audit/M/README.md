# Full-width image searches leave gaps between valid shifts

A 128 by 16 template fits at 17 positions in a 128 by 32 image. All 17
positions start at the left edge. The packed image method keeps an interval
of 2,049 shifts before selecting those answers. The remaining 2,032 shifts
start inside a row and wrap into the next one. The method discards them
correctly. The practical question is how much work went into producing them.

## Where the gaps come from

With image width W, height H and a full-width template of height h, the
valid offsets are 0, W, 2W and so on through (H − h)W. Flattening the arrays
puts (H − h)W + 1 coefficients between the first and last valid offsets,
inclusive. Only H − h + 1 of them contribute answers. Blocking a long
template into panels shortens each product but preserves that interval.

The check uses a nonconstant template with H = 32 and h = 16, varying W
from 8 through 256 in powers of two. There are enough placements for the
packed path. Transposing would increase the padded template length, and
the interval already exceeds the template length, so the panel rule keeps
one whole product. The cost of discarded shifts grows with W even though
the answer length stays at 17.

For W = 128 the template has 2,048 pixels. Its score bound of 133,171,200
requires four bytes per coefficient in the implementation. The flattened
product has 4,096 input fields and 2,048 template fields. The retained
interval occupies 8,196 bytes before the decoder skips the gaps. The
decoder avoids constructing Python integers for those skipped positions.

## An alternative for narrow placement ranges

The cost calculation in `improved` already splits regularly spaced offsets
into lanes. The independent `column_scores` in `audit.py` applies the same
principle to image columns. Each column is a polynomial in a radix B,
with one pixel per digit. For horizontal position x, multiply image column
x + j by reversed template column j, then sum these products over j.

An image pixel at row y + i and a template pixel at row i meet at exponent
y + i + h − 1 − i, which equals y + h − 1. Thus one coefficient of the sum
gives the whole dot product for offset (x, y). Every coefficient, including
a partial overlap, is at most 65,025 times the template area. Choosing B
strictly above this bound prevents carries. No multiplication pairs pixels
from unrelated columns. Each product still has partial vertical overlaps.

For each horizontal position, a prefix sum of squared row segments gives
the squared norm of each image window. Moving right removes one squared
pixel and adds another per row. Adding the template norm and subtracting
twice the dot product gives the squared error. If there are fewer vertical
than horizontal positions, the demonstration transposes both arrays and
restores row-major order afterward.

| Dot product construction at W = 128 | Products | Fields per product | Pairs of fields | Shifts kept before selection |
| --- | ---: | ---: | ---: | ---: |
| Flattened | 1 | 4,096 × 2,048 | 8,388,608 | 2,049 |
| Column sums | 128 | 32 × 16 | 65,536 | 17 |

Field pairs count the terms in a fully expanded polynomial product.
Python can multiply large integers without enumerating all these terms.
The table describes operand shapes and gives no runtime ratio. Both
constructions pack 6,144 input fields in this example. The alternative
creates more integer objects, makes 128 multiplications and adds their
products. It also squares 6,144 pixels for the norms using Python loops.
The existing method uses packed operations for these norms.

A useful next step would select the column route only for very few valid
horizontal positions and sufficiently tall columns. With C horizontal
positions and template width w, it requires Cw products. A wide placement
range, short columns or extra transposition can erase the savings. The
existing constant-template shortcut avoids the dot products entirely.
The same regular spacing occurs when matching a sequence of complete
multichannel sensor readings, with one column per sensor and no valid
start partway through a reading.

## Verification

Run `python3 -B audit.py TRIAL.py IMPROVED.py` with two trusted, inspected
modules. All cases are constructed in memory. An independent definition
checks every requested result from `direct` and `improved`, plus the column
method on images. The checks require plain tuples of plain integers and
compare the complete replies again after all later jobs.

* The image tests include all 2,048 assignments of two possible black and
  white row orientations to a seven-row image and four-row template. Every
  one takes the packed path. Other tests cover narrow placement ranges,
  transposition, rotation, simultaneous intensity inversion, one pixel,
  exact fits and the 24-bit boundary at areas 258 and 259.
* Cost tests cover signed fields, short final panels, padded stride lanes,
  repeated and reversed requests, constant inputs and large common origins.
* Journey tests include all 361 ordered pairs of multisets of one to three
  durations drawn from 0, 5 and 17. Additional tests exchange the legs and
  stretch and shift the duration grid, including the zero bins.

All 2,115 image jobs, 21 cost jobs and 367 journey jobs matched. Each main
implementation returned 23,182 integers across the 2,503 jobs. All 7,121
replies, including the image alternative, matched on recheck. The exhaustive
coverage applies only to the stated small families.
