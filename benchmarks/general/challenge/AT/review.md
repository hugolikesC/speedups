# Sparse snapshots under a stronger control

The suffix test has broad potential for bounded, order-preserving updates.
Two endpoint runs prove independence without requiring a formula for the
process. Its main risk is persistent dependence. Even a single unresolved
unit of state can force a full replay, and two failed probes can suppress
useful skips after a regime change.

The competing implementation sorts unique positions and restores both
levels of request order. It uses the algebra of each transition to avoid
running two histories.

- **Smoothing.** Twelve steps give `(x + S) >> 12`, with S the sum of
  successive pixels shifted by 0 through 11 bits. Only a single carry
  depends on x. To decide whether the preceding output reaches threshold
  k, move backward across pixel p with the new threshold `2k − p`.
  Stop when the test is constant or the preceding snapshot is reached.
- **Viewport.** Each focus event clamps the top to its visibility
  interval. Intersect intervals backward. A disjoint older interval
  forces the nearer endpoint of the suffix intersection.
- **Inventory.** A suffix acts as a translation followed by a clamp.
  Scan up to 32 events backward. Subtracting a sale shifts the translation
  and can lower the upper endpoint. Adding a delivery can raise the lower
  endpoint. Meeting bounds decide the result. Otherwise replay just the
  preceding gap and apply the summary.

For a long unresolved inventory gap the competitor also tries one packed
prefix calculation. With capacity C below 256, require each flow to be
at most 255 − C. For n events, pack changes little-endian and add the
initial stock in the low position. Multiplication by `(256**n − 1) / 255`
forms cumulative sums in the low n bytes. Verify both post-sale levels
and levels plus sales against C. At the first invalid event, no earlier
carry or borrow can have corrupted its byte. Underflow wraps above C,
and pre-sale stock cannot exceed 255. Either violation is therefore
detected. Keep the verified prefix and resume ordinary processing at
the first violation.

Tested separately from position zero, the packed check certified 7,216 of
8,751 and 7,709 of 7,709 requested-prefix events in the two balanced
recordings. In the two smaller stores it certified just zero and three
events. It pays for temporary buffers and integer operations linear in
the tested length even on failure, so the competitor only attempts it
once, after an unresolved suffix. The endpoint test remains more general.

Run `python3 -B check.py /path/to/trial.py` with CPython 3.10 or newer.
The checks compare complete ordered answers, exact types and saved replies.
