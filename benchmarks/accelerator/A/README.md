# Reserving bench time for custom cabinets

A workshop needs one reservation length per cabinet in queue order. Each length
is a count of five-minute slots. Matching cabinets occupy separate positions.
The ordinary job revises one held batch over 28 snapshots. Each revision
selects three to eight units for reconfiguration and may add or drop one
at the end. A selection can reproduce the current design. The adverse job
replaces the queue with a fresh batch at every snapshot. Both use the same
estimator and have no external fields.

## Specification and rates

A cabinet is an integer from 0 through 16,383. The high seven bits describe
the shell and the low seven describe the fittings. The estimator accepts every
combination. The generator uses the available space when picking fittings.

| Bits, low bit numbered 0 | Meaning |
| --- | --- |
| 13–12 | Height in mm, 720 plus 360 times the field |
| 11–7 | Width in mm, 400 plus 25 times the field |
| 6–5 | Open, single door, hinged pair or sliding pair |
| 4–3 | Drawer count |
| 2–0 | Shelf count |

The example rates use 15-second work units. A shell takes 28 units plus
one per started 250 mm of perimeter. Add eight for a width of at least
900 mm and six for a height of at least 1,440 mm. Add five per shelf,
24 per drawer, four once if any drawers are present and respectively
0, 14, 24 or 32 for the front. The score is the total in seconds. Round
up to whole slots once per cabinet, after adding both parts.

Code 1920 has no fittings and measures 775 by 720 mm. Its 2,990 mm perimeter
takes 12 units on top of 28 for setup. The resulting 600 seconds fill two slots.
Widen it to 800 mm and code 2048 needs 615 seconds, reserving three slots.

## Compiling the reservation rule

Each call builds a 16 KiB table from the rates before processing the first
queue. No previous job or future queue contributes to its construction.

1. Evaluate the 128 shell codes. For the fittings, evaluate 16 combinations
   of drawers and fronts with zero shelves. Extend each into eight consecutive
   shelf counts by adding five units per shelf. The resulting 128 fitting
   costs fit in bytes since the maximum is 143.
2. Build a byte sequence giving the slots for successive work totals.
   Zero maps to zero, units 1 through 20 map to one, 21 through 40 to
   two and so on. For a shell costing S units, the 256-byte window starting
   at S maps every fitting cost F to the slots for S + F. Applying
   `bytes.translate` to the fitting costs therefore rounds the combined
   duration exactly. The largest shell takes 66 units. Even the padded
   window through 66 + 255 units needs at most 17 slots per entry. There
   are 22 distinct shell costs, so 22 translations produce 2,816 row bytes.
3. Concatenate those rows in shell-code order, repeating equal rows as needed.
   Row H and column L occupy offset 128 × H + L, exactly the original code.
   `operator.itemgetter` gathers each frame from the table in one call.
   Every frame has at least eight positions, so the result is a tuple of
   integers, preserving order and repetitions.

With the table built, every position needs one lookup even when a batch
contains entirely new designs. Returning every position still takes linear
work and storage. A short job with few distinct designs can favor caching
only the observed codes. A large or sparse domain can make the full table
impractical.

## Transfer and checks

The gather also works with opaque pure functions. In `check.py`, a fresh
dictionary computes and stores the **final** value in `__missing__`.
Running `itemgetter` on that dictionary handles hits, first occurrences
and duplicates in a single ordered pass. The first request for a key calls
both functions. Later requests reuse the completed answer. This requires
the item alone to determine the answer for the life of the dictionary.

For the dense table, a runtime needs a guaranteed split into independent
additive costs, a small finite domain and a bounded final projection.
For example, print orders can combine press setup and independent binding
work before rounding to billing units. If a shelf takes longer in a wider
cabinet, width must enter the fitting calculation too. Matching a few
sample outputs cannot justify the split.

Run `python3 -B check.py` with Python 3.10 or later. It checks both streams
for seeds 1 and 2, a hand-calculated queue, and every possible code against
fresh evaluation and a separate calculation in seconds. On the two ordinary
jobs the dictionary evaluates 270 and 269 distinct codes for 4,687 and 4,662
positions. On the fresh batches it evaluates 3,328 and 3,404 distinct codes
for 5,340 and 5,448 positions. These counts exclude the cost of dictionary
lookups, insertion and output construction.
