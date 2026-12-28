# Trace range demand backwards through edits

`improved(payload)` takes a reduction name, an immutable initial sequence
and an ordered tuple of jobs. Each job applies its splices in order and
reports on a half-open window of the resulting sequence. A splice replaces
`[a,b)` with a patch. All offsets refer to the current version. A queue of
single-splice jobs can also use five fields per job. The result is a tuple
of all reports in chronological order. The entire queue must be available
up front. A decision based on an answer ends the batch.

A small selection can be expensive even if it shares no input with another
selection. Consider two reports on opposite ends of a long immutable log.
Correct the last few records before reading the first end, then insert a
header before reading the second end. A mutable working copy touches the
entire log. Walking backwards lets us locate both reports in the original
and the patches using only the edits and endpoints.

## From demand to answers

Work backwards from the last report. Keep a sorted list of boundaries.
Each interval between consecutive boundaries has a flag saying whether
any report already encountered needs its contents. The exterior intervals
are always unused. At a read, cut at its endpoints, set the intervening
flags and log the two slot indices. A new cut copies its old flag to both
children. Record that flag to decide whether the children must eventually
be joined.

To reverse a splice, locate the inserted material in the current version.
Scan each demanded part of that patch and save its summary. Replace the
patch by one unmarked interval for the removed material, or no interval
for a pure insertion. Only earlier reports could still require the removed
items. Carry a common coordinate offset so an edit before all boundaries
takes one translation. For internal shifts adjust the shorter side of the
boundary list. A splice wholly inside a marked interval can log a single
operation joining its left flank, patch and right flank. In an unmarked
gap only the coordinates matter.

At the initial version, scan the marked intervals. Now replay the log
forwards on an array of summaries. Install patch summaries, fold each read
from left to right and retire each cut immediately after its last use.
Join its children if its old flag was set. Otherwise discard their values.

For example, read the full flow sequence `(4, -5, 3)`, replace the middle
event with `(2, -1)` and read again. The later read needs both flanks and
the patch. The earlier read also marks the removed event. Replay gives
`(2, 4)` and `(8, 8)`. If the earlier read were absent the removed event
would never enter the sweep's scanner.

## Why it works

Every marked position belongs to some read in the suffix of the queue.
Splitting preserves this fact and marking a window takes the union with
one more read. Across an inverse edit, each position outside the patch has
exactly one predecessor in the previous version, shifted when necessary.
Patch positions have none, so their demand terminates at that patch.
Removed positions have no successor, so they start unmarked. This proves
by induction that the sweep scans each demanded source occurrence exactly
once. Inserting identical data twice still creates two occurrences.

Replay reverses the structural changes in the opposite order, restoring
each read's slot indices. A cut retired into a marked parent has two
complete summaries because both children inherited its demand. An
unmarked parent has no remaining reader. Thus replay needs only an exact
associative summary for concatenation, with an empty result. Order matters.

* Flow stores the total and maximum prefix including the empty prefix.
  Shift the right peak by the left total before comparing peaks.
* Lines counts LF bytes and stores first, last and maximum line lengths.
  Joining can extend the line at the cut by the right leading length.
* Peak joins maximum absolute sample values by maximum. Rejects adds
  counts of nonzero bytes. Numeric input uses signed integers.

The same sweep could summarize the longest run of consecutive missed
deliveries in a corrected dispatch history. Keep the length, missed prefix,
missed suffix and longest missed run. A run crossing a cut joins the left
suffix to the right prefix. No application-specific order of edits or
alignment to records is required.

## Comparisons and costs

Source-slice masks share demanded occurrences and can fold stretches for
groups of readers. The reversible split log plans forwards and saves a
view of fragment IDs per read, potentially quadratic storage. Its fixed
coordinate variant overwrites slots and can scan values that are replaced
before any observation. This sweep reverses the direction of planning.
It retains two indices per read, retires cuts on forward replay and can
skip entire invisible patches. All three methods can achieve the same
scanner volume on overlapping reads. Grouped folds can require fewer joins.

Let W be jobs plus edits and V the number of demanded source positions.
Each read introduces at most two cuts. Each inverse splice adds at most
two cuts and one interval for deleted material. Every saved patch slot
consumes a slot in this accounting. Thus the sweep stores O(W + 1)
descriptors, summaries and replies and makes O(W + 1) scanner calls.
Temporary slices and line splitting can use space linear in the longest
scan. Searches take O(W log(W + 1)) comparisons. List movement, coordinate
shifts, marking and repeated folds can cost O(W squared) overall, plus
O(V) scanning with bounded integer costs. The sweep never materializes
a whole edited version.

The dispatcher uses native range counts for read-only rejects. Otherwise
it estimates possible reuse as total requested length less the longest
window. Its heuristic budget is W times a per-operation allowance plus
W times floor(W / 16). The allowances are 64 flow items, 96 peak items,
512 text bytes and 2,048 reject bytes. Below budget it counts the items
a copy-on-write implementation would duplicate. It still sweeps if that
count reaches four budgets. Otherwise it edits a private buffer as needed
and scans each read. This fallback can incur repeated copies and shifts.
The allowances are engineering choices. Neither the reuse estimate nor
the copy estimate predicts elapsed time.

## Reproduction and limits

Run `python3 -B check.py` with the paths to `trial.py` and
`competitor.py` in that order. Python 3.10 or later suffices. The checks
compare all five entry points with an independent immutable replay,
including nested tuple types. A second pass forces the sweep and uses
unique position labels to verify exact order, coverage and absence of
duplicate scans. The 660 batches include both supplied seeds, empty and
overlapping edits, arbitrary binary bytes, large signed changes, compact
jobs, generated histories and four extra families per reduction.

The moving-header example has 80 full body reads with a header change and
a one-item correction between reads. Both existing sharing policies fall
back to direct execution at this queue length. The sweep is selected for
all four reductions. These are sums of lengths passed to local scanners.

| Reductions | Direct per batch | Sweep per batch | Sweep calls | Equivalent binary joins |
| --- | ---: | ---: | ---: | ---: |
| Flow or peak | 81,920 | 1,103 | 195 | 5,495 |
| Lines or rejects | 655,360 | 8,271 | 238 | 6,478 |

Each sweep volume is the original body length plus 79 visible corrections.
On the two distant reads all methods request 37 items. The existing
policies copy 65,536 initial items into a working buffer. The sweep scans
37 items in three parts and makes one join. With fixed edits and fixed
read widths the avoided copy grows linearly with initial length.

The disjoint family exposes a loss of selectivity. Sixteen wide, separate
reads admit the sweep, which scans every requested item in 48 calls plus
32 joins, against 16 direct calls. The extra bookkeeping is likely to
hurt, especially for native byte counts. For short fragmented windows
the dispatcher declines sharing. On the supplied read-only reject jobs
the native path also scans all requested bytes. Scanner volumes exclude
internal passes, planning, copying, memory allocation and assembly. The
join count assigns k minus one binary joins to a nonempty fold of k
parts and excludes identities. These counts establish no runtime ranking.
