# Checking interval reuse on a rotary print controller

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py`
with Python 3.10 or later. Both evaluators receive the same edits and
queries in order. A failed comparison raises an exception.

Each command reports its calibration plus the incoming wheel phase
minus its absolute program position. It then advances, holds or homes
the wheel. The summary preserves length, sum, first and last readings,
number of upward changes, peak value and first peak position. Joining
summaries must count the change across the boundary and preserve the
earlier peak on ties. Items and summaries reject comparison and hashing.

The oracle visits each command directly for ordinary requests. For huge
advance counts it sums the descending startup states and complete laps
of phases 0 through 16. Each lap contributes 136 before calibration.
Counting wraps gives the number of rises. The script checks this formula
against literal stepping from all 29 states.

| Stream | Queries | Repetitions | Replacements | Clears |
|---|---:|---:|---:|---:|
| Editing a print program | 43 | 40 | 21 | 1 |
| Startup paths, changing phases and repairs | 11 | 100 | 9 | 1 |
| All intervals of a 34-command single-state program and boundary edits | 641 | 1 | 1 | 1 |

The stress sequence changes the entry state of a previously split
subtree, reuses an item at different offsets and changes the cycle
anchor after clearing. The single-state sweep reaches a clipped last
block and crosses the exact range cache limit.

Both evaluators matched the oracle on 870 operations each. All 1,672
saved replies also matched after the engines left scope. This audit
does not exhaust transition graphs or trigger the exact repetition
cache limit. A change near the start can still propagate through the
entire interval when downstream entry states keep changing.
