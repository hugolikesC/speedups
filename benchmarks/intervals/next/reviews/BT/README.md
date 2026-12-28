# Checking interval order across cache resets

Run `python3 -B audit.py PATH_TO_INTERVAL_PY PATH_TO_CANDIDATE_PY` using
Python 3.10 or later and trusted source files. Each evaluator receives
the same operations in order. The script compares every result to a
separate model, checks that mutators return None and checks saved answers
again after releasing the evaluators. A mismatch raises an exception.

## A label printer with partially used rolls

The incoming state counts labels used on a seven-label roll. A job costs
one unit plus its position modulo five, one unit per label, and eleven
units per roll change. The result includes the final state, job count,
elapsed time and sum of completion times. Joining two schedules delays
every job on the right by the duration on the left.

The oracle derives each completion time from cumulative label consumption.
For a repeated job it sums the roll changes in groups of seven visits,
keeping the original position fixed. This checks counts up to 2⁶³−1
before and after editing the same item without relying on power tables.

## A manifest with overlapping endpoints

The stateless scanner emits the ordered sequence of absolute positions
and job sizes. The oracle directly enumerates a slice. This exposes a
reversed, omitted or duplicated fragment even when values repeat.

Width 13 gives a stride of three. The test covers 512 strides at eight
divider levels, then introduces ten unaligned endpoints. This targets the
directional cache limit of 4,104 entries. Short queries also turn over
the exact reply cache. Further requests cross the divider at 768, touch
a clipped last block and revisit positions after duplicate writes and
a batch changing every other block. The two granularities matter because
a width boundary can fall inside a stride.

| Calls per evaluator | Query | Repeat | Replace | Clear |
|---|---:|---:|---:|---:|
| Printer | 72 | 56 | 15 | 2 |
| Manifest | 561 | 13 | 3 | 1 |

Both examples wrap items and contributions in immutable, unhashable
objects that reject comparison. The checks cover selected valid histories.
They do not prove correctness for all cache sizes or state transitions.
A limit on entry count alone cannot bound the bytes occupied by growing
manifest fragments.
