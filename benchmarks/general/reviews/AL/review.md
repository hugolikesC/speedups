# Choosing a depot by worst travel time

**Verdict — a loss for the original policy here, and a narrower win for
reusing rejection witnesses.** On 144 fresh matrices the original metered
first-column bound read 221,344 cells. Full scans read 221,184. Simply
stopping each row as soon as it lost used 67,534. The best aggregate count
came from trying a remembered obstruction immediately. Delaying that test
until fourth place bought a stronger worst-case bound at a cost of 3,513
more cell reads on this mix.

## What transfers

Each candidate depot has a row of integer travel times to the same set
of neighborhoods. Return the least pair of (row maximum, original depot
index), or `None` for no depots. Rows are nonempty, rectangular and stable
within a call. No metric structure, advance index or change hints are
assumed. Call `Selector("fourth")` once and pass each snapshot and a
`Work()` counter to that instance. The counter can be replaced between
requests without changing decisions.

The direct reference reads all rows. The remaining policies fully rescore
the previous winning index when valid, otherwise row zero, then visit all
other rows in natural order. Meter tests column zero when its budget
permits and computes an entire row maximum if necessary. Its eight initial
credits, refund, cap and 15-candidate cooldown match the original policy.

Cut fuses testing into the maximum calculation. Given incumbent (v, k),
a single value at least `v + (i < k)` eliminates row i. This preserves
earlier indices on ties even when a later row was scored first. If no
value eliminates the row, its full maximum becomes the new incumbent.
This works for any minimum of maxima over independently accessible,
side-effect-free integer terms.

Latest moves the most recent rejecting column within this request to the
front. Eager also remembers the rejecting column per row across requests.
It uses the shared column when the two latest rejections agree, otherwise
the row's own witness. Fourth makes the same choice only after three
ordinary tests. Both variants check index validity, test each cell at
most once and store indices only. The cache resets when a nonempty
matrix changes row count. A stale witness changes order alone.

For any row, Cut and Fourth have the same incumbent by induction. If Cut
stops within three cells, Fourth reads exactly those cells. Otherwise
moving a single remaining cell forward adds at most one read before Cut's
stopping point, which was at least four. Thus **Fourth reads at most 5/4
as many cells as Cut on every input**, including after arbitrary switches.
The same argument with zero prefix gives Eager a factor of two. Neither
bound covers management or comparison costs. A row-local witness requires
access to the underlying terms, which a black-box score may hide.

## Attempt to falsify

Run `python3 -B independent.py` on CPython 3.10+. Each of seeds 41 and 73
runs four consecutive families without resetting state, 18 requests each.
Every request has 24 rows of 64 cells. Ordinary times vary from 10 to 99.
One depot peaks at 100 and every other depot has one spike from 130 to
230. Local rotates the preferred depot every six requests and independently
redraws each losing row's usual spike location with probability 1/10.
Common puts all losing spikes in a newly drawn shared column. Stale and
Early alternate each losing row's spike between zero-based columns 3 and 4,
then 0 and 1, reversing parity on adjacent rows. The last three families
favor index zero.

| Policy | Local | Common | Stale | Early | All cells | Score comparisons |
|---|---:|---:|---:|---:|---:|---:|
| Direct | 55,296 | 55,296 | 55,296 | 55,296 | 221,184 | 221,040 |
| Meter | 55,302 | 55,348 | 55,347 | 55,347 | 221,344 | 221,200 |
| Cut | 28,652 | 29,306 | 6,030 | 3,546 | 67,534 | 119,534 |
| Latest | 28,998 | 4,392 | 6,426 | 3,942 | 43,758 | 72,364 |
| Eager | 10,178 | 5,562 | 6,468 | 3,984 | 26,192 | 37,792 |
| Fourth | 11,932 | 7,759 | 6,468 | 3,546 | 29,705 | 43,876 |

Counts include discovery. A probe is already in the cell totals. Comparisons
count maximum reductions, cutoff tests and score-pair decisions. Input
generation is shared and separate, with 221,184 initial cell assignments
and 3,456 overwrites. Each hinted policy reads and writes one winner per
request. Meter used 224 probes and 580 balance updates, saving only one
64-cell score. Each cutoff policy formed 3,312 thresholds. Latest, Eager
and Fourth each updated within-request rejection state 3,290 times. Eager
and Fourth each initialized 48 slots across both seeds, retained 24 indices
per stream, and wrote 3,290 slots. Eager looked up 2,556 slots against
Fourth's 1,674. Other policies retain constant state. The script reports
these categories separately, excluding generator dispatch, index arithmetic,
loop mechanics and test instrumentation from score comparisons.

Against Latest, Fourth saved 14,053 reads and 28,488 score comparisons.
Those savings must pay for the table, witness selection and extra control.
Latest wins on Common. Cut beats both cached policies on Stale. On Early,
Fourth matches Cut's reads but still writes the table. This is a synthetic
stress mix with sparse spikes. Dense rows, cheap native reductions or
mandatory input materialization can erase the benefit. There is no timing
claim. The approach draws on early abandonment, move ordering and cached
witnesses for constraint rejection.

The replay checks all six policies against an exhaustive scan on every
request, all 1,024 two-by-five binary matrices and 500 variable-shape
queries with seed 407. It checks both read bounds and keeps the ordered
answers for rechecking after the selectors are destroyed.
