# Routing cartons to packing shelf lights

A carton label contains 13 decimal digits, a hyphen, a shelf row from A
through Z and a bay digit from 1 through 8. The controller numbers the
lights from 0 to 207 in row order. For example, `0000000000087-K7` goes
to light 86. The carton number identifies the box and does not affect
its destination.

Each input is exactly 16 printable ASCII bytes. The generator assigns
each seed the next block of 8192 serial numbers. The largest possible
serial is 2 to the power of 43, which fits in 13 decimal digits. Every
row of eight boxes visits all eight bays before moving on to another
shelf. Neither conversion uses the seed, serial order or delivery order.

## One batch

The scalar operation subtracts the ASCII codes for A and 1 and computes
eight times the row number plus the bay offset. Short batches use that
operation directly. For a batch of identical labels a single calculation
suffices after checking equality.

For other batches of at least 32 labels, joining the records puts each
row letter at offset 14 of its record and each bay at offset 15. Two
strided slices collect those bytes in input order. Each column becomes a
little-endian integer, with one base-256 digit per input. A third integer
has a one at each digit position.

Let R, B and U be those integers. The result is
`8 * R + B - (8 * 65 + 49) * U`. Distributing over the powers of 256
gives exactly the scalar light number at each position. Intermediate
carries are harmless because Python computes the whole expression
exactly. Every final digit fits in one byte. Writing exactly one byte
per carton preserves zeros even at the end of the batch. Converting
the bytes to a tuple produces plain integers in the original order.

The extra storage and arithmetic grow linearly with the number of
labels. Joining records copies their serial numbers too. That cost can
dominate a cheap conversion, especially on short batches. The cutoff
is a heuristic. Variable-width labels would break the column offsets,
and a shelf with more than 256 lights would need a wider representation.

Run `python3 -B -bb check.py` to compare both paths against an independent
shelf directory, including mixed orders, repeated labels and zeros.
