# Reusing ordered queries across splices

A query often cares about the **next** record of a particular kind.
A document extractor seeks titles before reading section text. A job log
reader alternates between starts and finishes. A plotter interprets
translations, scales and stamps in order. An edit can shift hundreds of
observations without changing any of them. The test below checks one
gap and adjusts its length without visiting the shifted observations.

## Contract

`Guarded(query, rows, work).answer` is the first result. Call
`apply(p, d, added, work)` to replace the zero-based slice [p, p+d) by
a tuple of rows and get the full new result. Use valid in-bounds splices
and a `Work()` counter. The engine owns its list. Each row is an immutable
(tag, value) pair with a one-bit positive integer tag.

A fixed, deterministic, side-effect-free query reads only via `take(mask)`.
This consumes through the first remaining row whose tag intersects the
integer mask and returns that pair. No match returns `None` and ends
reading. A query may stop early, choose masks from previous answers, and
return any immutable value. It cannot inspect skipped rows, positions,
input length or object identity, or retain the reader. A query returning
absolute source offsets would break reuse after an insertion.

## Sufficient condition

For each successful read store its mask and exclusive end, one past the
selected row. Each entry covers skipped rows followed by one selected
occurrence. Finish with a sentinel at length + 1. Its mask is the final
unsuccessful request's mask, or zero for an unread suffix.

Find the first corrected end e greater than p. A hit requires **p+d < e**
and no inserted tag matching that entry's mask. Equality would delete the
selected row. This confines the deletion to skipped rows and supplies only
new skipped rows. All earlier reads are unchanged. The current request
therefore uses the same mask and reaches the same row or the same end
condition. The remaining stream after that row is identical, so induction
preserves every subsequent choice and the complete result. The sentinel
also covers appends and empty streams.

For example, on a job log another start is invisible while awaiting a
finish. The identical insertion while awaiting a start can change the
result. Keeping only positive matches misses such new records. An
unordered comparison also fails. Starting at zero, add one twice and
double to get four. Placing the doubling between the two additions gives
three with the same multiset.

## Shifts and costs

Keep the original ends fixed. A hit changes just one interval length by
`len(added) - d`. Store these changes in a sparse one-based Fenwick tree.
At search step s the accepted prefix i is a multiple of 2s. Node j = i+s
therefore covers exactly (i,j]. Its correction plus the accepted prefix's
drift gives the shift of original end j. Descending powers of two find the
last end at most p. The last in-bounds rejection is the next end, which
exists because of the sentinel. All interval lengths stay positive.

With m entries including the sentinel, construction adds m appends to a
direct run. With word-sized masks and indices and ordinary dictionary
costs, a test takes O(log(m+1) + h) for h inserted headers inspected.
A hit updates at most O(log(m+1)) cells and returns the saved value.
A miss retires at most 2m index entries, runs the query, and normally
records a fresh index. After two consecutive failed tests the engine runs
six queries without recording, including the second failure, then records
on the next run. This can miss opportunities when the workload changes.
Only one tape, at most m correction cells and one answer persist.

Both paths copy the initial list and perform identical slice edits.
Removing d rows and adding b costs O(d+b) plus moving the suffix for
size changes and possible list reallocation. Physical edits can still
cost linear work. Consumers traversing the result still pay for it.
Reuse pays when the cost of full queries and answer construction avoided on
hits exceeds all extra tests, recording, correction and retirement costs,
including initial recording. Different units below have different costs.

## Replay and evidence

Run `python3 -B experiment.py` and `python3 -B check.py` from this directory
with Python 3.10+. The direct baseline runs the same query from the
beginning with no tape. Each result is compared in full. Counts below
exclude the first run, shown separately by the script.

| Sequence | Hits / edits | Rows read direct / guarded | End probes | Inserted tags checked | Correction writes | Entries built / retired |
|---|---:|---:|---:|---:|---:|---:|
| Document | 72/78 | 50124 / 3852 | 702 | 48 | 260 | 2322 / 2419 |
| Jobs | 72/78 | 39984 / 3072 | 702 | 48 | 248 | 1542 / 1624 |
| Plotter | 72/78 | 39984 / 3072 | 702 | 48 | 258 | 2310 / 2406 |
| Mixed jobs | 13/96 | 49758 / 43049 | 324 | 22 | 59 | 6043 / 6081 |
| Dense changes | 0/48 | 24576 / 24576 | 108 | 0 | 0 | 4620 / 4620 |
| Identical rewrites | 0/48 | 24576 / 24576 | 108 | 0 | 0 | 4620 / 4620 |
| Late match | 0/1 | 768 / 768 | 9 | 256 | 0 | 386 / 385 |

The first three scripts deliberately mix twelve safe edits with one
invalidation per round. Mixed jobs samples edits independently of the
trace. Dense changes and even exact rewrites of a selected record incur
extra work. A conflict in the last inserted header can waste the entire
header scan. These are operation counts, with no elapsed-time conclusion.

The script separates query calls, reads, mask requests, lifting steps,
guard lookups, output entries produced, common list movement and live
index size. Built counts tape entries. Writes include new correction
cells. Retired counts both types released on invalidation. The second
script also reconstructs every corrected end against an independent
iterator, including 4,342 exhaustive small splices and 195 accumulated
gap edits.

This draws on dependency tracing in self-adjusting computation, predicate
invalidation for absent matches, incremental parsing and Fenwick prefix
sums. The experiment makes no priority claim.
