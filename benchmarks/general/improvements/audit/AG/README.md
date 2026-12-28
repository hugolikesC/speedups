# When an unused transition matches every recorded key

The keypad evaluator stores each view's transition addresses. On wide tables
it assigns the distinct written slots byte tags 1 through 255 in order of
first appearance, cycling back to 1. A byte search locates possible readers.
Checking the full address keeps collisions safe. The cost of verifying those
candidates can depend strongly on the order of unrelated edits.

## Two batches with identical answers

The test uses a 260-entry table initially filled with zeros. Six saved
sequences contain 1,024 zero keys in total, including two empty sequences
and a duplicate. Each length is even. The following three writes introduce
the first two distinct slots.

| Batch | First write | Second write | Third write |
|---|---|---|---|
| Aliased | 0 gets 1 | 0 gets 0 | 1 gets 1 |
| Permuted | 1 gets 1 | 0 gets 1 | 0 gets 0 |

While slot 0 holds 1, a pair of zero keys visits states 1 then 0 because
slot 4 still holds 0. Slot 1 is never read. Every view therefore ends in
state 0 throughout both prefixes. The tables agree after the third write.

Both batches next set slots 2 through 254 to 1. Slot 256 is the 256th
distinct address written. It alternates between 1 and 2 for 32 writes.
The entire trace still reads only slot 0. Every write changes a record.
Removing redundant writes cannot prevent this case.

In the aliased order both 0 and 256 have tag 1. Each search returns the
next position, whose address check fails, until a final search reports
exhaustion. In the permuted order slot 0 has tag 2. One search establishes
absence each time.

| Middle block only | Search calls | False candidates |
|---|---:|---:|
| Aliased | 32,800 | 32,768 |
| Permuted | 32 | 0 |

These are deterministic counts from a separate model of the search loop.
The model verifies the all-zero trace condition from the prefix. Both
orders still cover the trace bytes. The distinction is that one order
returns to Python to inspect every position. With E such edits and L keys
this can require E times L false checks for zero affected views.

Four final edits make this more than a test of absence. Setting slot 0 to
64 makes the second key read slot 256. The two-key view must now report 2,
then 1 after another edit to 256. Restoring slot 0 hides slot 256 again.
Discarding previously irrelevant writes would have lost the 2. The test
compares both entire histories, including this transition into active use.

## A guard for absent readers

The demonstration keeps the exact set of addresses read across all current
views. Apply every replacement to the table. If its address is absent,
reuse the previous immutable snapshot. Each transition still sees the same
value as before, so induction on the key position preserves the trace and
the set. A live edit can change the trace even with an unchanged final
state. The demonstration rebuilds both the set and the answers after each
such edit.

Both batches required 292 membership checks and skipped 287 replays. The
initial build and five rebuilds visit 6,144 keys in total, each with a set
insertion. This version can lose when a small number of live paths change
often, since the rebuild visits all paths.

For an incremental implementation, maintain a reader count for each writable
address while building the trace. Decrement the old address and increment
the new one whenever a saved edge changes. An edge that remains in place
needs no count update. A zero count then avoids even the byte search. This
requires up to one counter per distinct writable slot and additional work
on route changes. The same guard can help an incremental formula engine
where many cell edits concern no current formula and compact dependency
tags collide.

## Scope of the checks

Run `python3 -B audit.py TRIAL_FILE IMPROVED_FILE` with the two reviewed
sources. The independent reference evaluates every view after every edit.
The checks require tuples of tuples of exact integers in input order and
verify saved answers again after later jobs.

The suite enumerates all 256 two-state, four-key transition tables. Each
uses every sequence of length zero through two, longer repeated routes,
duplicates, a no-op, flips of all eight slots and restoration in reverse
order. Additional jobs cover a reroute with unchanged output, empty inputs,
moving promotions, line rounding on both sides of the packing limit and
all 101 integer percentage rates. Grid checks include stride changes,
negative half ties, duplicate points and large integer elevations.

The two reviewed functions agreed with the reference on 267 jobs, 5,439
snapshots and 125,175 ordered values each. The read-set demonstration
also agreed on every keypad job. These checks cover selected valid inputs
and establish no elapsed-time advantage.
