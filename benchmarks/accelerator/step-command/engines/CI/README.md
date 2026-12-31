# Checked schedule advancement with signed integers

Short runs update a separate vector so every row sees the old state. For longer runs, two complete periods can reveal a fixed point, alternation or constant displacement. For an affine period, successive displacements follow its linear part. Equal consecutive displacements therefore prove constant drift.

Otherwise the engine composes steps in order, squares the period and applies powers selected by the period count. It finishes with the remaining individual steps. Two alternating matrix buffers suffice. Dense work is cubic in field count per composition and logarithmic in the number of periods.

With at most sixteen fields and operand magnitudes through 2²⁹, even the sum of absolute products plus the offset fits signed 64 bits. Larger operands use signed bounds before multiplication and accumulation.

If powering fails, a bounded retry checks up to 256 literal steps or seventeen period displacements for repetition. An unproved result returns failure for wider arithmetic. Intermediate growth can force that fallback even when the answer fits.
