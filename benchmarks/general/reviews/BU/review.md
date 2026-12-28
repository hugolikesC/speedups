# Transfer test of deferred prefix repair

**Verdict — a useful niche optimization.** Early convergence can eliminate
most fold evaluations. The default guard can also discard all that potential
because of a read that reaches no edited item. The tested correctness and work
bounds held. Neither bound guarantees a large reduction in step calls.

## New application and independent competitor

A stock ledger starts at zero. Each signed change sets the stock to
`max(0, min(100, stock + change))`. Receipts above capacity overflow and
unfilled demand expires. A read returns stock after exactly the requested
prefix of the currently corrected ledger. This uses an exact immutable
state and a cheap, order-dependent step.

An independent block cache keeps one pair of incoming and outgoing states
per complete group of eight changes. An edit invalidates only its group.
A read visits complete groups in order. An intact group with matching input
can return its saved output by determinism. Otherwise fold that group afresh
and replace the pair. Scan the final partial group literally. This works for
any step satisfying the reviewed equality contract.

## A one-read change in behavior

Use 64 changes, eight repetitions of `(0,100,-20,-20,-20,-20,-20,-1)`.
Read 64 once. For each replacement of index 8 by 2 through 25, read 64
then 9. Insert S reads of prefix 8 after the first replacement, before
its full read. These reads end immediately **before** the correction.
The receipt at index 9 restores stock to 100, so only two steps per edit
are needed after the initial fill. Prefix 9 still exposes each correction.

All columns count step evaluations on complete, ordered answer lists.

| Family | Reads | Edits | Direct | Prefix | Repair | Guard | Blocks | Frontier |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Refill, S = 0 | 49 | 24 | 1816 | 1408 | 112 | 112 | 280 | 112 |
| Refill, S = 15 | 64 | 24 | 1936 | 1408 | 112 | 112 | 280 | 112 |
| Refill, S = 16 | 65 | 24 | 1944 | 1408 | 112 | 1408 | 280 | 112 |
| No saturation | 49 | 24 | 1816 | 1408 | 1408 | 1408 | 1432 | 1408 |
| Late refill | 51 | 26 | 1944 | 1527 | 231 | 1527 | 400 | 1527 |

The first edit costs a mark and an audit. Each unaffected read costs a
probe and an audit with zero credit. At S = 15 the budget is exactly 32.
At S = 16 it reaches 34, triggering a permanent fallback and one last
probe. All 24 corrections then require 56 calls each. The width of the
actual correction never changed.

## Improvement implemented in independent.py

Store the number of verified prefix edges in a scalar. A read within that
frontier returns its checkpoint immediately. No mask probe or budget test
is needed. An edit below the high-water mark lowers the frontier and sets
its bit. While repairing, remove the first mark and look up the next
independent mark once. Walk forward until that mark, the read limit or
equal state. An equal state verifies the gap to the next mark. Credit only
the part requested. On an interrupted propagation, mark the first unfinished
edge. Thus the frontier is always the earliest suspect edge or the end of
cached work between events.

This preserves the same fallback thresholds with explicit accounting for
bit removals and comparisons. It also avoids setting a successor bit on
every changed step. The extra scalar requires a read comparison and a
minimum on each marked edit. It retains the original permanent fallback.

## Discovery and maintenance

All methods copy 64 input references, dispatch one event at a time, assign
each edit and emit each reply. Prefix, repair, guard and frontier initialize
65 checkpoint slots. Blocks initializes eight empty slots. For S = 16 the
additional work is as follows.

| Method | Checkpoint or pair stores | Discovery and maintenance |
|---|---:|---|
| Prefix | 1408 | 24 truncations |
| Repair | 88 | 24 marks, 64 probes, 48 bit removals and state comparisons, 24 pushes |
| Guard | 1408 | 1 mark, 17 probes, 17 audits, 1 switch, 23 later truncations |
| Blocks | 32 pairs | 24 invalidations, 240 group probes, 208 input comparisons |
| Frontier | 88 | 65 frontier tests, 24 marks and minima, 24 removals, 48 comparisons, 48 audits, zero next-mark probes |

Each call reads an item and produces a state. Memory beyond inputs and
replies is linear in the number of checkpoints or groups for bounded state
size. Bit operations here involve at most 64 positions. The demonstration
prints separate counters. Policy charges omit ordinary loop control and
stores and weight different operations equally. For S = 16 the value of
1296 saved steps and 1320 saved checkpoint writes must exceed added control
and maintenance relative to simple prefix caching. No elapsed-time conclusion
follows for a cheap clamp.

## Adverse families and verification

With alternating changes 1 and 0 and the same corrections, no suffix
reconverges. Repair spends 1344 comparisons, 1344 probes and 1320 pushes
without saving a single call against prefix caching. In a second family,
start with zeros, read 64, replace index 0 by 1 and read 64. Then replace
index 9 by 100, read 64 and apply the 24 corrections. Both guards give up
during the first long propagation and lose to the block competitor. The
frontier fixes unproductive probes without solving changes in workload.

Run `python3 -B independent.py ../../global/AV` from this directory or give
the directory containing the reviewed experiment as the argument.
The oracle refolds from scratch. Checks cover the five traces, an empty
ledger, all 2401 four-event sequences over a seven-event alphabet, and
96 generated queues of 96 events. They recheck saved replies after other
evaluations, verify the reviewed credit and upkeep bounds, and exercise
the frontier with and without fallback. No mismatch was found.
