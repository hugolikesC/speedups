# Checking shared cycles after edits

Run `python3 -B audit.py PATH_TO_INTERVAL_PY PATH_TO_CANDIDATE_PY` with
the two reviewed source files. Both engines receive the same requests.
An independent cursor simulator supplies expected results. Any mismatch
raises an error and exits unsuccessfully.

A strip layout editor has twelve columns. Commands print a narrow or
wide glyph with wraparound, advance to the next tab stop, backspace
without crossing the left edge, or return to column zero. The ordinary
case checks every event's absolute source position, command, incoming
column and outgoing column in order. It mixes edits and repeated commands
with clipped ranges and changes of starting column.

The adverse case first learns a tab cycle from column 11. Starting later
at column 1 reaches column 4, partway around the same cycle. Backspacing
from column 11 also enters a path already traversed from column 6.
A cached contribution must preserve the order of the approach, complete
laps and partial lap. Tests cover short counts, exact boundaries and
counts through 2^63 − 1. Both commands are then replaced twice in the
same block. Other checks revisit evicted positions and edited data after
clearing summaries.

For long runs the requested result consists of the ending column, command
count, sum of resulting columns, sum of each resulting column times its
one-based step number, and sum of absolute source positions. Appending a
segment shifts its step numbers by the left segment's length, so reversing
the join can change the answer. Each repeated command keeps its original
source position.

All five commands settle within twelve steps into periods dividing twelve.
At a fixed count modulo twelve, another twelve visits add a constant to
the ordinary sums. They add a linear function of the number of previous
blocks to the weighted sum. The oracle therefore uses three short literal
walks and exact second differences for long requests. This argument
depends on these command rules.

| Case | Queries | Repeats | Replacements | Clears | Calls per engine |
|---|---:|---:|---:|---:|---:|
| Ordinary | 51 | 20 | 11 | 3 | 85 |
| Adverse | 7 | 701 | 2 | 1 | 711 |

The audit checks exact types and values immediately and revisits 1,558
saved replies across both engines after releasing the engines. Opaque
items and contributions reject comparison, hashing and truth tests.
The long-run statistics are complete for that request but cannot detect
every possible reordering with equal moments. The tests cover a fixed
transition family and do not prove correctness for arbitrary callbacks.
