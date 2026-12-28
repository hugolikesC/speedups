# First matches with a sparse queue of uncertain positions

An ordered search can rule out a long prefix with one scan. If a write
creates an earlier winner, most of that evidence still holds. Keep the
positions where it might have stopped holding. When the winner disappears,
retest those positions in order before extending the search.

`improved(payload)` returns the initial first matching index followed by
one index per write. Positions start at zero and absence gives −1. A job
has a fixed rule and a fixed-length sequence. The three predicates test a
single offer, two adjacent appointments or the sum of three consecutive
loads. The last two comparisons are strict.

## Example

Suppose all 128 offers fail. A discount makes offer 30 eligible, then a
second discount makes offer 6 eligible. Position 30 goes in the queue.
Withdrawing the second discount requires checking 6 and revalidating 30.
After the first discount also ends, the queue is empty and the scan has
already reached the end. The answers are −1, 30, 6, 30, −1. The 97 offers
after position 30 never need another test during these changes.

## What the queue proves

Use the number of candidate starts as an internal sentinel for absence.
Keep a winner and a scan frontier, initially both at the first hit or the
sentinel. The frontier is the first position where a fresh scan can resume.
It can itself be a winner.

* Every start before the winner fails. A real winner passes.
* Between the winner and the frontier, every passing start must be in
  the queue. A queued start may also fail.
* From the frontier onward, rely only on the current cell values.

These statements hold after the initial scan. For width w, writing cell i
can change only starts from i − w + 1 through i, clipped to valid starts.
Check the candidates that can change the immediate answer in order. On
promotion, save the displaced winner if it lies below the frontier.
Add potentially changed starts strictly between the new winner and the
frontier. Other unqueued failures still have the same inputs. A set
coalesces duplicate positions and a min-heap orders them.

When a winner is lost, discard queued positions already ruled out by
this update. Revalidate the remaining candidates in increasing order.
The first success is exact by the queue invariant. If none passes,
scan from the frontier, skipping positions already tested on this write.
All writes update private storage, so a hidden edit is visible to this
scan. For a gap of at most one window width the engine can instead
retreat the frontier to the winner and clear the queue. This gives up
only a bounded stretch of evidence.

The general mechanism needs pure fixed-width predicates and stable
positions. The inner loops specialize it. Offers can rule out a changed
position directly. For bookings the left pair is checked first, including
when both ends of a meeting change. Increasing a load preserves existing
successes, so only earlier windows can improve the answer. Decreasing a
load preserves failures, so only a touched winner can require recovery.
No monotonicity in the position of matches is assumed.

For another application, an editor could report the first invalid
adjacent pair in a sequence of assembly instructions. A change affects
only the two pairs containing that instruction. The queue works even
when neither edit direction preserves success. Insertions that shift
positions or a global change to the compatibility rules would need new
invalidation logic.

## Cost and comparison

This combines the lazy prefix index's forward scan with the independent
witness and skipped-range method's direction tests. The difference is
how hidden changes are represented. Individual uncertain starts can
survive arbitrary nesting. The lazy byte index searches a potentially
linear prefix in native code. A single resume point or a discarded stack
of failure ranges can force a long predicate rescan.

Let R be the number of writes, M the number of cells, D the greatest
number of candidate starts reached by discovery, and S the peak number
of queued starts. Each edit can add at most w + 1 positions. Every
removal charges a previous insertion. A scan can revisit its frontier
once per resumption and regain at most w lost positions per retreat.
Thus the total number of predicate tests is O(D + wR). Queue maintenance
takes O(wR log(S + 2)) work with ordinary dictionary and set costs.
A single recovery can still drain the queue and scan a long suffix.

The first scan reads the original tuple. For M at most 8R, the engine
copies M references. Otherwise a dictionary stores writes and reads
unchanged cells from the tuple. The ratio is a storage heuristic.
Including setup and discarding the structures, extra storage beyond
the input and R + 1 answers is O(min(M, R) + S + 1). With an early
persistent winner and very few writes, a full M-cell copy disappears.
Integer arithmetic costs also depend on operand sizes.

## Checked cases and limitations

Run `check.py` with the reviewed original module and independent module
as its two arguments, in that order. It compares all five implementations
against full recomputation on both visible seeds, tiny overwrite histories,
overlapping hidden changes, very large integers and nested promotions.
The three adversarial jobs repeat four writes twelve times.

The table counts whole predicate tests by tracing one cycle after the
initial scan. All jobs have 128 cells. The booking cycle creates and
withdraws conflicts at 30 and 6 in the same order as the offer example.
The load cycle starts with ones and a quota of six. Raise cell 30 to five,
raise 85 to two, then restore 30 and 85 in that order. The second increase
breaks a saved range without producing a match.

| Cycle | Lazy byte index | Witness and skipped ranges | Sparse queue |
| --- | ---: | ---: | ---: |
| Offers | 4 | 102 | 5 |
| Bookings | 8 | 105 | 9 |
| Loads | 12 | 99 | 7 |

For loads, the sparse method checks start 28 on promotion and withdrawal,
then checks 29, 30 and 83 through 85. The range method instead revisits
29 through 125 after withdrawal. In all three cycles the lazy byte index
also searches the entire flag array at least once to prove absence.

These counts exclude flag searches, storage, dispatch, heap operations
and answer construction. They establish no elapsed-time ordering. A short
busy prefix may favor the direct loop. Many distinct hidden writes can
make a compact byte index much cheaper than a heap and set. A long scan
through the write overlay also pays for dictionary misses.
