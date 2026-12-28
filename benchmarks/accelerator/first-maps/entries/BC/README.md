# Lit cells per studio light wall cue

A studio uses a six-by-six wall of independently switched light cells. The
cue sheet needs a count of lit cells next to each layout. Each unsigned
36-bit integer describes one cue, with one bit per cell in row order. A set
bit means on. All cells count equally, regardless of their position.

The synthetic rehearsal starts with a layout selected by multiplying the
seed by an alternating bit pattern modulo 2 to the power of 36. The multiplier
is odd, so distinct allowed seeds give distinct starting layouts. Successive
cues toggle one cell at a time by applying a reflected binary Gray code to
that starting layout with exclusive OR.

The Gray code combines each index with a copy shifted right by one bit.
Its highest bit gives the highest index bit, then each lower index bit can
be recovered from the preceding one and the corresponding code bit. This
makes the codes distinct. Applying the same starting layout twice cancels
it, so mixing in the layout preserves uniqueness. At most 8192 cues vary
the low 13 positions while the other cells keep their starting settings.

The single-cue calculation counts set bits. The batch version passes the
same integer method directly to map, saving a Python function call per cue.
It builds the output tuple in request order without a table or assumptions
about neighboring cues. Each occurrence is counted separately. For very
short queues, creating the iterator and tuple can dominate the work. A
caller already using the integer method directly has the same algorithm.
