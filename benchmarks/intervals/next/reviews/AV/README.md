# Auditing cached intervals with label print orders

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py` with
Python 3.10 or later and two trusted, reviewed source files.

Each order gives a product code, a marking flag and a number of copies.
The incoming state is the next free column on the sheet. The reply gives
the final cursor state and an ordered list of runs. Each run records its
absolute source position, code, flag, starting column, copies and completed
rows. Repetitions of one order form a single run.
Joining merges adjacent runs only at a shared source position. It preserves
the first column and adds copies and completed rows.

The oracle computes absolute label positions directly. For a repeat, it
multiplies copies by the count, including at the maximum legal count.
Items and contributions reject comparison, hashing and truth tests.
The audit checks exact field types and order on return and checks saved
answers again after releasing the evaluators.

The seven-column sheet test changes an order immediately before a shared
cut. The right side keeps its items but may need a different starting
column. Other checks cover duplicate corrections, a clipped final block,
retained repeat results and clearing after edits.

The single-column roll test exhausts the split allowance with distinct
endpoints, then slides a preview to establish a reusable center. It edits
just outside both edges, forces turnover of the recent-answer cache and
changes the first item inside the center. Reopening overlapping previews
can expose stale content even after exact answers have been discarded.

| Scenario | Queries | Repeats | Replacements | Clears |
|---|---:|---:|---:|---:|
| Sheets | 50 | 11 | 10 | 2 |
| Roll | 1,078 | 2 | 5 | 1 |

Both evaluators matched the oracle across these 1,159 calls per evaluator.
The traces cover one block width and two state counts. They check outputs
without asserting internal cache hits. Distinct endpoints can require two
scans and a join for a range that a direct evaluator scans once.
