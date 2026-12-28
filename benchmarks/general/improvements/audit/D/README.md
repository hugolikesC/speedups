# A one-item change can hide millions of shifted positions

A batch of corrections can move a long unread region many times. The
dispatcher counts the initial copy into a writable buffer. Once that
buffer exists, further insertions and deletions add nothing to its copy
estimate. This matters even when every result is different and every
selection is tiny.

## A moving calibration entry

Consider a log of signed changes. Each report asks for the net change
and maximum prefix sum of the last five entries, allowing the empty
prefix. Before every report, alternately insert and remove one calibration
entry at position 1. Also replace the middle of the last five entries
with a fresh signed value. Those last five are now `(4, -8, v, 6, -3)`.
The net is `v - 1`, so the 48 distinct values of `v` force 48 distinct
answers. Extending the unread prefix by one zero leaves all answers intact.

There are 48 jobs and 96 splices. The flow allowance gives a budget of
`144 × (64 + 9) = 10,512`. The sum of the requested lengths less the
largest is only 235. The second decision therefore compares the initial
copy length with four budgets, or 42,048 entries. The two neighboring
inputs take different paths under that rule.

| Initial length | Inferred dispatch | Initial copy if plain | Suffix positions shifted if plain |
| --- | --- | ---: | ---: |
| 42,047 | Writable buffer | 42,047 | 2,018,208 |
| 42,048 | Backward sweep | 42,048 | 2,018,256 |

Each insertion or removal changes the offsets of exactly N − 1 surviving
entries for initial length N. The table counts these positions in the
contiguous buffer model. It says nothing about allocator behavior or
physical memory traffic. Equal-length replacements add no shifts.

On both inputs direct scans cover 240 items. A separate call to the
backward sweep with counting callbacks saw 50 scans covering 52 items
and 96 equivalent binary joins. The two unedited flanks contribute four
items once. Every correction contributes its own middle value. The early
calibration changes require only translations of the live coordinates.

With Q reports and the same two edits per report, put N one item below
four budgets. The budget grows quadratically in Q. The dispatcher still
selects the buffer and the number of shifted positions grows cubically.
The sweep keeps a constant number of live boundaries on this family and
scans Q + 4 items. This is a work comparison for bounded-size values.
It is not a timing measurement or a bound on all edit patterns.

## A conditional reduction before dispatch

The audit implements a two-pass check in `_crop`. First track the length
after each job. Let D be the greatest distance from the end to the start
of any nonempty selection. If the initial sequence is shorter than D,
decline the reduction. Otherwise keep its last D items and track the
current start of this suffix.

* An edit ending at or before that start changes only the start offset.
  This includes insertion exactly at the boundary.
* A length-preserving edit inside the suffix can use local coordinates.
* Any other edit ends the attempt. Keep the original batch in that case.

These conditions preserve the last D entries by induction at every edit.
Translate each nonempty read by subtracting the current start. Empty
reads can use an empty local range anywhere. The operation preserves order
and contents, so it also works for line boundaries and prefix maxima.
In both calibration batches it reduces the source to five items and
removes all length-changing edits. All 48 reports can be evaluated with
a fixed buffer and 240 item visits.

The check takes two passes over the job descriptions and can copy D items
plus the translated descriptors. It can waste work when a late splice
crosses the boundary or one early read demands the whole log. A simpler
dispatch change would accumulate suffix lengths for internal resizing
edits as a separate warning about buffer work. A large estimate alone
cannot guarantee that a fragmented sweep will be worthwhile.

The same issue can affect a printer that previews only the final label
in a spool while earlier labels gain and lose optional fields. The
suffix reduction applies if every change to the final label preserves
length and earlier changes stay before the retained suffix.

## Verification

Run `audit.py` with `trial.py` and `improved.py` as its two arguments.
The reference applies splices by immutable concatenation and scans the
resulting windows directly. Each test compares full replies, including
nested types and chronological order, with the original direct routine,
the proposed dispatcher and a separately forced sweep.

For each of the four reductions the audit tries every splice interval
of a two-item source, one patch of each length from zero through three,
and every pair of before and after windows. It then undoes the edit in
the new coordinates and repeats the original read. All 1,464 batches
per reduction agreed. The suffix check accepted 580 of those per
reduction. Each accepted projection was verified by both the reference
and the dispatcher.

Six more batches per reduction cover empty queues, compact jobs, binary
line breaks, large signed values, overlapping patches and wide selections.
Including both calibration batches, all 5,882 cases agreed. The audit
rechecked 62 saved sets of answers after subsequent work. The enumeration
covers the stated shapes and chosen values. It cannot establish correctness
for every splice history.
