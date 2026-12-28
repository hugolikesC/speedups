# One idle report can trigger a second log scan

The historical reader gave the same complete answers as direct replay and
an independent forward model on 3,006 jobs. The most avoidable cost appeared
in a garage log. Moving a single zero change to another garage preserved
every observable state and saved 4,028 row fetches on a 4,096-row log.

## Why the scan repeats

Each garage starts with a capacity, an occupancy and a cumulative refusal
count. Consecutive arrivals combine into one addition with a ceiling.
Consecutive departures combine into one subtraction with a floor. The
reverse reader stores one total per run and budgets 4Q + 64 runs for
a job with Q reads. Filling that budget triggers a
search for a safe starting point followed by forward replay of the
unfinished block.

The test starts garage 7 at (80, 70, 13), records 4,027 changes for a
different garage, then records 34 pairs of a departure and a zero change
at garage 7. One final read of garage 7 must return (80, 36, 13).

| Query and log variant | Direct fetches | Reverse reader fetches |
|---|---:|---:|
| One final read | 4,096 | 8,124 |
| Move the penultimate zero report to the other garage | 4,096 | 4,096 |
| Original log with the same read requested twice | 8,192 | 4,096 |

The reader groups zeros with arrivals. Each interior zero separates two
departures. The original suffix fills all 68 slots. The
reader visits those 68 rows once and the earlier 4,028 twice. Moving one
interior zero leaves 66 runs. Duplicating the read instead raises the
budget to 72. Either change avoids the extra traversal.

**Suggested change.** Skip a zero garage delta when collecting reverse
edits, after handling replacements. For capacity C and valid occupancy u,
clamping u + 0 to [0, C] returns u and the excess is zero. This holds at
both limits and for a garage of capacity zero. Skipping the update
preserves every original cut, needs no preliminary pass and lets all 34
departures share one run. The extra zero test can cost more on logs where
nearly every change is nonzero. The same issue occurs in inventory or
quota logs with periodic reports during idle intervals. It requires
changes with no observable side effects.

The audit checks this identity independently by removing zeros and mapping
each cut to the number of retained rows before it. It covers all 729
six-change words over −1, 0 and 1 for each of two starting states. Reads
cover every prefix, including ties created by deletion, and an absent key.

## A second limit with wide integers

Start empty, apply 255 unit departures and end with a departure of
2 raised to 65,535. Occupancy stays zero. Reverse summation carries the
65,536-bit magnitude through every merge. For each addition, charge the
larger operand's magnitude in bits. The audit projects 65,791 bits for
forward evaluation and 16,777,216 for merging and applying the combined
run. With N changes and a final magnitude of L bits large enough to
dominate N, the respective width sums grow as O(N + L) and O(NL).

An alternative fold starts another same-sign chunk when the accumulated
width exceeds both 64 and twice the incoming width. Applying the chunks
chronologically gives the same clamps. The demonstration uses two chunks
and charges 67,329 bits. A bounded reader would need to count both chunks
against its storage budget, which can itself cause another scan. These
widths model addition operands only. Large departures are a stress test
for unbounded integers.

## When older history still matters

A pair of tile histories changes the starting image beneath overlapping
patches. A second pair changes the starting command menu beneath repeated
selections. Each job requests a tied earlier cut and the final cut twice.
Complete coverage lets the reverse reader stop after 17 tile rows or nine
menu rows. Leaving one byte unwritten or one command short forces it
through the other 256 rows. Only the earlier cut then distinguishes the
two starting states. The last edit hides that difference at the final cut.

## Reproduction and scope

Run `audit.py` with the original module and then the improved module as
its two file arguments under Python 3.10 or later. The reference snapshots
all slots at requested cuts during a forward traversal. The checks compare
29,854 answers per method, including nested types and order. They also
cover empty inputs and 72 garage jobs varying replacements, tied cuts
and the position of a budget exhaustion around a read boundary.

Row counts come from separate calls using a tuple subclass that records
integer row fetches. Each metered result is checked against the ordinary
input's reference. The audit rechecks all 6,034 saved result tuples at
the end. Fetches omit grouping, hashing, arithmetic, allocation and output
construction. Neither these counts nor the width model establish elapsed
time. The submitted reader is unchanged.
