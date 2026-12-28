# Reusing the weights across channels

A fixed layout lets one edit update a column of contributions at once.
The best opportunity here is to share that column across several outputs
with the same weights. The arithmetic still scales with the row count.

For lighting, the challenger keeps three independent totals. Each channel
needs just 16 bits per pixel because its maximum is 255 × 256. With 12 lamps
and 144 pixels the coefficient columns have 3,456 bytes of digit capacity,
down from 10,368 in the submitted packed method. This measures capacity
only. Both allow 48 accumulator bits per pixel and publish the same RGB
planes. Each edit now needs three shorter products with small multipliers
and three additions. Extra Python operations can outweigh the narrower
arithmetic. For assemblies the same 32-bit packing as the submitted method
remains a strong choice. The challenger rounds each replacement before
updating its weighted column.

For the eight-category log the challenger gathers and sums powers of 256
once per window, then transposes the histogram bytes. That replaces 1,024
category counts with 128 gathers and sums, each touching every event in
its window. For windows longer than 255 it can still index up to 31
categories by capping each frequency at eight. Every enabled subset then
has the same threshold decision. A selected frequency reaching eight
suffices on its own, and otherwise the selected counts are exact. Even
after removals the largest capped sum is 248. With 32 such categories a
byte would wrap, so the challenger uses direct translation there.

**The main risk is setup.** On a short log with many categories, even
one byte per window and category can exceed the raw event volume. Here
the challenger translates the concatenated windows in one pass per changed
table and counts within each original span. That choice can lose on a long
stream of tiny edits. Neither approach eliminates the cost of publishing
the replies. No elapsed-time comparison was made.

Run `python3 -B check.py path/to/trial.py` with a trusted copy of the
trial. All four implementations matched a scalar oracle in value and
exact type across 64 jobs and 839 snapshots, including every enabled
subset of an eight-category example with oversized windows.
