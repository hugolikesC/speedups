# Deferred edits and paired byte views for a moving window

A chart can keep showing one part of a dataset while other parts receive
large patches. An incoming patch already contains the new rows. Keeping a
reference to the patch can avoid copying or evaluating any of those rows.

`improved(payload)` processes requests in order. It combines the eager
column method's immediate repairs with a smaller coverage interval and a
deferred edit log. The maximal dirty runs method instead finds stale rows
by searching a separate array of flags per view. Aligned page caching is
another useful control. All these cache designs require fixed positions
and deterministic, independent row functions. A cumulative sum would
invalidate the local repair rule.

## What stays current

On a miss, build both byte columns for a window four times the requested
length, centered on the request and shifted inside the dataset. Cap its
size at the row count. These choices favor nearby reads and mode changes.
For example, the two columns could show the lowest and highest inventory
of each item across shops, with one byte per shop's stock level. Updating
a distant aisle then costs one log entry regardless of its length.

* While coverage is partial, retain references to the ordered patches.
  Repair only their intersections with the window in both columns.
  Empty reads still commit writes. A hit copies the requested bytes to
  an immutable reply, so later writes cannot change it.
* For a partial miss with at most eight pending patches, slice the stored
  rows and apply the clipped patches in order. Keep the log for later
  misses. On a wider rebuild covering every row, or a miss with a longer
  log, apply the pending edits to the whole directory once and clear them.
  Allocate a writable directory only when needed.
* With full coverage the two columns are sufficient. Every future read
  lies inside them and every patch supplies the replacement rows. Drop the
  directory and stop logging. A complete replacement resets both columns
  and the log. If it is the final patch of a request, all earlier writes in
  that request are immaterial. Map only the selected mode and range.

For any fixed index, clipping a sequence of overwrites to an interval
containing that index preserves its last writer. Thus both forms of replay
give the same visible rows. Immediate repairs maintain this property on
hits, including overlapping edits. No later request is inspected.

## Producing both columns together

The following specializations use established packed arithmetic and the
pairwise minimum and maximum algorithm. They start at 64 rows. The cutoffs
and window padding are heuristics.

**Text.** Pack lengths and space counts as base 256 digits. Subtraction
gives letter counts without borrowing because each count is bounded by its
length. Join the lines with spaces, adding a space at each outer edge.
Two adjacent spaces detect an empty line, boundary whitespace or repeated
spaces. If none occur, every line has one more word than spaces. The
255-byte limit prevents overflow. Otherwise use ordinary splitting for
the block. This relies on the alphabet of ASCII letters and spaces. The
validation pass joins up to 4,096 lines at once.

**Readings.** Check for a common width, join the rows and gather each
reading position by strided slicing into a packed integer. For each byte
pair, set the top bit of the first and clear it in the second before
subtracting. The difference is in 1 through 255, so no borrow propagates.
Its top bit compares the lower seven bits. When the original top bits
differ, the first operand's top bit decides the comparison instead.
Shifting the selected bits down by seven and multiplying by 255 makes
disjoint byte masks for a conditional exchange.

Compare readings in pairs, feeding the smaller to the running minimum
and the larger to the maximum. For odd widths initialize both from the
unpaired reading. For even widths the first pair initializes both.
This takes ceil(3w/2) minus 2 packed comparisons for width w. For the
768 by 12 chart with both views requested, that is 16 packed comparisons
or 12,288 lane comparisons. Two separate reductions take 16,896 scalar
comparisons. Each packed operation still processes an entire column and
allocates intermediate integers. Gathering and checking the layout also
cost work. Total byte work remains linear in the matrix size.

Ragged rows, widths exceeding the row count and matrices over one MiB
use ordinary reductions. Bitmaps use the built-in integer methods.
The window and log apply to all three record types.

## Costs and counterexamples

For an existing window, maintenance visits each patch descriptor and
computes two bytes per intersecting row. Short log replay checks at most
eight descriptors per miss and copies only clipped rows onto the window
slice. Long replay can pay for an entire directory of N references plus
all pending patch lengths. A miss projects both modes over the new span.
Additional storage includes two bytes per cached row, one reference per
pending patch, temporary conversion buffers, the optional N-entry
directory and all returned data.

The following counts follow from the request shapes in `check.py`. A
projection means producing one row's value for one mode, including values
computed together. Counts are per record type.

| Method | Distant writes | Alternating ends |
| --- | ---: | ---: |
| Direct | 4,096 | 256 |
| Aligned pages | 320 | 64 |
| Maximal dirty runs | 256 | 16 |
| Eager columns | 17,664 | 256 |
| Paired window | 1,024 | 2,048 |

Distant writes alternate modes for 32 reads of rows 130 through 257 in a
1,024-row dataset. Each writes 256 rows starting at 600. Eager columns
build 2,048 values and update 61 columns of 256 values each over the
session. Dirty runs evaluate fewer rows than the paired window but copy
8,192 patch references into the directory and mark 15,616 dirty bytes.
The paired window slices 512 row references once, logs 32 edits and never
replays them. Every method returns 4,096 bytes. A separate test moves into
the edited region to force replay. With a fixed small window and no misses,
even patches proportional to N can stay at constant work per descriptor,
given already materialized immutable input.

Alternating ends requests eight rows at opposite ends of 512 rows for
32 reads of a single mode. Each miss rebuilds 32 rows for both modes.
This is a poor fit. Frequent full replacements also leave little to reuse.
Irregular text may pay for validation and splitting. These counts give
no runtime ranking.

Run `python3 -B check.py TRIAL_PATH COMPETITOR_PATH` with Python 3.10 or
later. The checks compare each method with a scalar oracle, including
exact types, retained replies, both visible seeds, every ordered pair of
byte values and mixed sequences of edits.
