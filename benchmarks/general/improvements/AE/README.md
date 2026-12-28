# Certify a region of queries on a shared constraint table

A production planner often tests several quantities against the same stock
snapshot. The quantities can all differ. After a successful scan, retain the
table itself for that layout. On a second use, compute the range of quantities
it supports. A later query in that range can pass without visiting a single
part. A new snapshot invalidates the proof even when the layout and length
stay the same.

The same idea applies to calendars and placement checks. Keep the last table
that passed an ordinary scan per layout. Use object identity to recognize it,
then require plain tuples of plain integer records and plain integer query
fields for the proof. The implementation validates the records during
construction. A failed type check disables construction on that table and
can cost a second scan. No table hashing or equality walk is needed. All
state belongs to one call.

## What the proof stores

* **Stock.** For a part with stock 17, reservations 2 and usage 3, every
  nonnegative integer quantity through 5 fits. Intersect all such ranges by
  keeping the smallest floor of available units divided by usage. Test the
  current bound by multiplication first and divide only when tightening it.
  Zero usage either permits every quantity or blocks all of them. This bound
  decides both acceptance and rejection.
* **Meetings.** A successful interval separates all bookings into those
  ending at or before its start and those starting at or after its end.
  Keep the latest end in the first set and the earliest start in the second.
  An empty side is unbounded. Every interval inside this gap is free, with
  equality allowed at both ends.
* **Fixtures.** At center P store the minimum of floor(distance from P to
  a pin) minus that pin's radius. Call this minimum C. The integer square
  root is necessary only when a pin can tighten the current bound. For a new
  center Q and radius r, require C at least r and squared displacement at
  most (C − r)². The triangle inequality then puts Q at least r plus each
  pin's radius away from that pin. Tangency passes. An empty table allows
  every placement.

Leaving a gap or disk gives no verdict. A successful rescan builds a new
region. For example, a printer can similarly certify a range of job scales
against fixed page margins by intersecting the scale intervals that fit each
object. This transfer needs a cheap containment test and a trustworthy way
to recognize unchanged data. Deriving those intervals is application work.

## When the tables change

The ordered scan and last failure policies supply the basic controls.
The several-offset policy contributed the nearer-end heuristic. The
two-ended competitor contributed tuple iterator length hints, retaining
both offsets until a later failure distinguishes them, and a credit limit.
A positional hint can only select a check. Each probe reads the current
entry and evaluates the current predicate. Failure of every probe to reject
leaves the entire ordinary scan available, including possible retests.

For example, index 3 and offset −7 in a row of length 10 name one record.
While all learned pairs came from one width, keep a second plan with one
probe per pair at that width. Use both hypotheses elsewhere. One maximum
required length guards the whole plan. Shorter rows filter invalid offsets.
A change in training width or resolution of a pair retires the compact plan.
The hints require pure independent predicates, with only the Boolean outcome
observable.

Each layout starts with 16 credits. A rejecting probe restores them. Each
probe preceding an ordinary passing scan costs one. At exhaustion discard the
plan and remember just the last scanned rejection. Two consecutive scanned
rejections sharing an end offset restart prediction, even after a long quiet
period. The limits of eight pairs and 32 layouts bound bookkeeping. Filling
a pair list or the layout dictionary and needing another entry clears that
collection. These are heuristics. Accidental matches can keep poor predictions
alive.

## Work and checks

With R rows and N total constraints counted across rows, the worst case is
O(R + N) operations for fixed-size numbers and ordinary dictionary lookup.
There are at most 16 probes per row. Building or editing a plan can copy up
to 16 offsets. An unsuccessful validation can inspect a prefix before the
ordinary scan. The method stores at most 32 table references, which can
extend their lifetimes, plus bounded metadata and the O(R) result. Large
integer arithmetic, division and square roots have additional bit costs.

The three shared-table examples each have 32 distinct accepting requests
and 64 records. By construction every request after the second lies inside
the second request's region. The ordinary scan and the two-ended competitor
each require 2,048 record visits per example. The new method needs 64 on
the first scan and 64 for construction, then 30 region tests. In general
that changes work on a covered run from O(R times table length) to
O(R + table length). This is a conditional improvement. The alternating
fixture example moves between opposite sides of one pin at tangency.
Every request escapes the previous region. All 48 rows need all 64 visits
and the extra arithmetic can lose.

Run `python3 -B check.py TRIAL_FILE COMPETITOR_FILE` with the two reviewed
sources. The following counts come from fresh-table replays with counting
tuple wrappers preserving iterator length hints. Each visible job combines
seeds 1 and 2. The checker compares complete typed replies on the originals
and replays. The shared-table counts above are derived separately since a
wrapper would change the exact tuple type.

| Fresh tables | Rows | Ordered | Last failure | Several offsets | Two ends | New |
|---|---:|---:|---:|---:|---:|---:|
| Stock | 288 | 9653 | 7666 | 3807 | 3639 | 3633 |
| Meetings | 288 | 12915 | 11248 | 4681 | 4698 | 4690 |
| Fixtures | 288 | 13197 | 10146 | 1931 | 1958 | 1837 |
| Scattered shortages | 288 | 22794 | 22851 | 22837 | 22800 | 22884 |
| Churn, quiet period, recovery | 80 | 1461 | 1314 | 1346 | 1298 | 905 |
| Fixed width with rotating failures | 64 | 2240 | 2271 | 296 | 392 | 296 |

These counts include discovery, speculative visits and retests. They exclude
arithmetic, plan maintenance and interpreter costs. The several-offset
policy visits fewer records on meetings. Ordered scanning wins on scattered
shortages. A fresh unindexed table where any position alone might reject
requires every record on acceptance. The region proof cannot remove this
work. No general speed advantage follows from these counts.

## Numeric boundaries

The two-ended competitor's horizontal projection disagreed with the ordered
scan on two additional floating point inputs. With both x coordinates equal
to 2⁵⁴ as floats, equal y coordinates and both radii 1.0, adding or subtracting
one rounds back to the center. The projection accepts coincident disks.
Separately, with center zero, radius 1.4e154 and a zero-radius pin at integer
x equal to 3 times 10¹⁵⁴, squaring the radius produces infinity. The reference
compares a finite integer square against infinity and rejects. That second
case tests arithmetic compatibility even though the exact geometric answer
would accept. The checker reports both disagreements explicitly.

The new scan uses the original coordinate difference. It skips the vertical
calculation only when the radius sum is an integer at most 2²⁶ and the
absolute horizontal difference reaches that sum. For nonnegative radii
the squared threshold is then exact even in binary64, and adding a
nonnegative squared difference cannot put the result below it. Other cases
keep the reference squared comparison. The reusable region proofs use
integer arithmetic only.
