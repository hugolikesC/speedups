# Printing labels for craft card packs

Each print ticket is a 20-byte ASCII record. It contains four catalogue
digits, a slash, a ten-digit print job number, a slash and a four-digit
line number. Job and line identify the carton to label. Only the catalogue
number appears in the lookup.

For example, `1234/1000000001/0002` gives the integer 1234. The four
digits select shade, surface finish, sheet dimensions and pack quantity,
in that order. Its label is `Ivory linen card, 210 x 297 mm, 20 sheets`.
Leading zeros are significant in the record. Integer division recovers
all four fields even when the first digits are zero.

## Distinct tickets and shared work

A generated job cycles through k products. Starting at a seed-dependent
offset, the catalogue advances by 137 per distinct product, modulo 10000.
Since 137 and 10000 are coprime, the first 8192 positions in that sequence
are distinct. Using the line's zero-based position modulo k selects the
same product on every pass. Line numbers distinguish all tickets, and the
empty job needs no product.

Repeated catalogue numbers can share the entire label. Even when every
number differs, there are only 100 shade and surface combinations and
100 size and quantity combinations. The batch implementation formats
each observed half once. Two ordered lookups and a string concatenation
reconstruct each label. If both halves are constant, one label suffices.

## Reading the columns

The batch implementation joins the records and takes every twentieth
byte at each catalogue offset. It reads each column as a little-endian
integer with one base-256 digit per ticket. Subtracting a column of ASCII
zeros produces decimal digits without borrowing between tickets. Ten
times one digit plus the next is at most 99, so neither two-digit field
can carry into another ticket. Writing exactly one byte per ticket keeps
zeros at both ends. This calculation uses the fixed record layout and
works for shuffled tickets, repeats and mixed print jobs.

Joining records and packing columns require temporary space proportional
to the batch length. Small batches can cost more than simple integer
parsing and formatting. When only a few complete labels repeat, caching
those whole strings can also avoid more allocations.

Run `python3 -B -bb check.py` for hand examples, both generated pools,
mixed batches and a comparison covering the entire catalogue.
