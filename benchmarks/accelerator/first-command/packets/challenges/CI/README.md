# Signed endpoints in a mixed batch

Two mixed batches exercise both signs of one million. Equal keys preserve
duplicate pairs, while a strict cutoff excludes every tied row. The other
commands test an empty range, a triangular sum, simultaneous updates and
signed walking costs. A long walk pays one negative charge before reaching
a positive self-loop.

The product batch checks a large negative result and cancellation to minus
one. The full batch alternates inclusive cutoffs across 128 requests with
the same formula. Both cutoffs include the two smallest keys. Only the upper
cutoff admits a cancelling weight.

Two batches end with an out-of-range key or unused column. Both must suppress
all earlier answers. Other failures put a coefficient outside the limit
beside a zero input and an excessive charge on an unvisited state.

The checker uses literal sums, matrix updates and doubling of walk lengths
to verify the expected bytes independently.
