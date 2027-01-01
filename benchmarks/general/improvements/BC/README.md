# Keep prefix reports until a visible edit invalidates them

A running calculation consumes fixed-position rows in order. Each request
first replaces some rows, then asks for all outputs before a cut position.
The result is a tuple of immutable report tuples. A write to position 80
cannot affect a report of length 80. If the writer restores row 80 before
anyone reads past it, even a longer report from before those writes remains
valid, provided its other inputs are unchanged.

## Commit on observation

`improved(payload)` retains only the longest prefix reached so far, plus
pending writes and a directory of report tuples already in the answer.
It processes requests in order. A dictionary keeps the last proposed row
per position. A min-heap identifies the proposals entering this read.
A full read with several writes instead sorts the merged batch once.

When an index enters the requested prefix, compare its final proposal
with the row used to compute the stored output. A restored row usually
requires no action. New positions are evaluated with their final values.
Among existing positions that require repair, the earliest index determines
which report lengths to remove from a second heap, ordered largest first.
There is no fixed eviction count. The caller already requires every
returned tuple to remain available. A shorter report can also be obtained
by slicing a longer one when its requested prefix is valid.

This combines deferred writes with the convergence rule of sparse repair.
Single-interval repair can revisit the unchanged region between two edits.
Sparse repair avoids that gap but invalidates reports when a write arrives
and keeps four sizes. Eager repair sorts the current patch and builds a
whole snapshot even if only a short prefix is requested.

## Why a suspended repair survives cancellation

Every stored transition still has the right row and incoming state unless
its position is pending or lies downstream of a pending position. Repair
from the earliest such point using the repaired preceding state. Replace
the output even if the outgoing state agrees with the old one. For
example, two receipts can both fill a store while reporting different
excess. At equal outgoing state the following unchanged transitions are
valid up to the next pending position, by determinism.

If a read ends while states disagree, mark its cut as a compulsory repair
unless the next row ignores its input state. This mark is separate from
the proposed row. Turning a list item into plain text can leave the next
item incorrectly numbered even if a later edit restores that next item's
original text. The mark prevents cancelling the necessary renumbering.
Processing all marks below the cut therefore certifies the complete reply.
A later unobserved write may leave a longer cached report stale, but it
cannot be returned across the write without first passing this check.

The same rule could maintain train arrival and waiting times after route
edits. A scheduled departure with enough slack can absorb a delay.
The waiting time at that stop still needs updating.

## Specialized loops

Stock balances come from previous outputs. Document numbering retains a
counter per boundary and constructs each numeric label once. Sensor repair
uses eager repair's translation rule on the demanded portion of a run.
A change of d to the previous reading adds d to all four integer readings
of an untouched relative packet. Induction carries the shift up to the
next edit, absolute packet or requested cut.

For a second shift of the same untouched span of at least 32 packets, the
decoder tries packed integer addition. It encodes the old readings in
16-, 32- or 64-bit fields, toggling each sign bit to bias signed values
into unsigned order. A repeated field of ones times the shift from the
original baseline adds that shift to every field. Checking both translated
extremes proves every field stays in range, so no carry or borrow crosses
a boundary. Toggling the sign bits back and unpacking four fields at a
time restores plain tuples of integers. Any different repair drops the
template. Large values or shifts use scalar arithmetic. Noninteger
readings disable translation and cause sequential decoding.

This is word packing, an established arithmetic technique. It applies to
additive runs only. The 32-packet admission rule is a heuristic. Building
the template scans and packs the span. Each use still moves linear bytes
and constructs every shifted tuple.

## Observations and limits

Run `check.py` with the reviewed original and challenger modules as its two
arguments. The checks compare complete results and nested types. A slot
below is one row reference in a distinct returned report tuple, counting
each tuple object once per job. This omits temporary objects, row arithmetic,
heap operations and the outer tuple of responses.

| Workload | Direct | Single interval | Sparse | Eager | Deferred |
| --- | ---: | ---: | ---: | ---: | ---: |
| Eight supplied jobs, seeds 1 and 2 combined | 48,352 | 31,096 | 31,096 | 32,524 | 31,096 |
| Eight overlapping views, per application | 7,872 | 7,872 | 7,872 | 7,872 | 2,688 |

The second test changes the last of 192 rows ten times. Each version is
read in full, then at lengths 16 through 128 in steps of 16. Retaining
the eight shorter reports saves nine copies of their combined 576 slots.
In a separate 256-row test, 24 writes to index one are each followed by a
one-row read and a restoration before the full read. Across all three
applications the other methods returned 25 separate full tuples each.
Deferred repair returned one full tuple 25 times.

In the supplied uninterrupted sensor jobs every correction changes all
readings. All methods retained 2,992 and 3,536 slots respectively. After
the initial scan, eager repair shifts 175 or 207 packets 16 times. Deferred
repair performs one scalar shift of that suffix and 15 packed translations,
including one template construction. These counts establish no runtime
advantage.

All five methods agreed on integer and text tests, including dense writes,
moving resets, partial reads and large signed values. Two extra floating
point probes expose limits beyond those examples. Changing a first reading
from 10¹⁶ to zero should reveal a following increment of 1.0. Eager
translation returns zero because the original sum rounded away that
increment. Replacing integer stock movement zero with floating zero leaves
integer outputs in both original incremental methods. Direct and deferred
repair return floating outputs.

With p pending positions and s cached lengths, heap insertions and removals
cost logarithmic work in the relevant heap size. Full batches can require
sorting p positions. Each cached length is removed at most once per
insertion. A miss copies the requested number of references. Additional
storage is linear in the maximum prefix, pending positions and cached
lengths, apart from variable-size values and required answers. Dense edits,
short runs and constantly changing report lengths can pay these overheads
without useful reuse. Moving existing rows by insertion is outside this
fixed-position model.
