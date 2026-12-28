# Auditing repeated actions with shared cycle entries

Run `python3 -B audit.py path/to/interval.py path/to/candidate.py` with
Python 3.10 or later and trusted source files. The audit compares both
engines independently with expected answers. An assertion failure exits
with a nonzero status.

## Ordered production summary

An editable batch schedule feeds a packing station. The state counts
units in an unfinished tray of eleven. A range processes successive
batches. A repetition runs one batch at the same schedule position.
The report includes the final state, step count, completed trays, the
sum of their one-based completion steps and the first and last six
event records. Each record includes the absolute slot, incoming and
outgoing states, quantity and a Boolean completion flag.

Joining reports shifts the right completion steps by the length on the
left. Swapping the operands can change the result. The short-walk oracle
replays every event and sums cumulative quantities in reverse order to
compute the same weighted total. Input commands and contributions reject
comparison, iteration, mutation and hashing. The audit checks nested types
and values immediately and revisits retained replies after engine disposal.

## Adversarial paths

The second example uses a programmable controller with two disjoint cycles,
a fixed point and branching paths. First a walk discovers the five-state
cycle from state 3. A three-step walk from 4 ends just before the anchor.
A new branch from 5 then reaches 4, whose path product can still be
unfinished. The checks stop before, at and after the anchor. Very long
walks use explicitly specified state sequences. The oracle counts visits
and sums their step numbers by arithmetic progression, through 2⁶³ − 1
steps, without using either engine's composition routines.

Running with 64 and 65 states exercises the change in state storage.
The sequence also crosses cache capacity boundaries, edits one of two
positions sharing the same command, overwrites that position repeatedly,
reads a clipped last block and clears both indexes.

| Calls per engine | Queries | Repeats | Replacements | Clears |
| --- | ---: | ---: | ---: | ---: |
| Tray schedule | 65 | 32 | 17 | 2 |
| Controller with 64 states | 69 | 381 | 2 | 2 |
| Controller with 65 states | 70 | 381 | 2 | 2 |

All 1,025 calls per engine matched in this run. The audit rechecked 1,996
saved replies across both engines. The summary is order-sensitive, but
different internal sequences can share a weighted total and endpoint
records. These examples cannot establish correctness for all graphs or
contribution types. Frequent invalidations can also prevent reuse of a
previously discovered cycle.
