# Count raster previews for a design editor

When a layer is imported, the editor reserves one slot for its original
image and one for each smaller preview down to a single pixel. Each input
is the longer edge in pixels, a nonnegative integer up to 10^12. Zero
means an empty layer with no slots. Each result is the number of slots
for that layer, in input order.

The editor halves each dimension, rounding down and keeping at least one
pixel on each axis. A 13-pixel edge therefore needs four slots for lengths
13, 6, 3 and 1. Halving a positive integer with downward rounding drops one
binary digit. The number of digits in the original length counts the levels
including the last one. Python's integer bit length also gives zero for
an empty layer. A renderer that rounds odd dimensions up needs a different
rule.

The scalar conversion uses this integer operation directly. The batch
version passes the same built-in method to map, avoiding a Python function
call around each conversion. It builds only the ordered result and keeps
no lookup table. It has no opportunity to reuse calculations across calls.
For a very short batch, creating the iterator and tuple can dominate the
work. Repeated edges still require one conversion per occurrence.

Synthetic lengths use an odd stride modulo 65536. The stride is coprime
to the modulus, so the sequence cannot repeat within 8192 positions. The
seed selects the start and stride. Neither conversion uses this ordering
or the generator's narrower range.
