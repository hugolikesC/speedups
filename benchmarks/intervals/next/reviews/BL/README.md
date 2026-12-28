# Auditing cached interval and repetition results

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py`
with Python 3.10 or later and trusted local modules. The audit reports
operation counts for each trace and exits with an error on a mismatch.

A print preview tracks a cursor on a 12-column form or a one-column roll.
Commands advance by a positive width, move to the next tab stop or feed a
new line. The answer includes the exit column, command and line counts,
and the first and last 34 movements. Each movement records the absolute
source position, command, starting column, ending column and line feeds.
Joining previews preserves order. Items and summaries reject comparisons,
hashing and truth tests.

Both evaluators receive the same operations. The independent oracle walks
ranges directly and computes repeated positions and line counts from
arithmetic on the starting column. For example, a tab on the wider form
moves to columns 4, 8 and 0 in sequence. Starting at 5 reaches 8 first.
Starting at 1 reaches 4 first. Reusing a cycle with the wrong starting
point would shift the preview even if its line count happened to match.

| Trace | Queries | Repeats | Edit batches | Clears |
| --- | ---: | ---: | ---: | ---: |
| Ordinary preview edits | 73 | 36 | 13 | 4 |
| Changed cycles and entering states | 28 | 579 | 6 | 1 |
| Moving edits and cached range boundaries | 563 | 18 | 19 | 1 |

The second trace enters previously discovered cycles at different points,
changes the repeated item, and crosses the position and repetition cache
limits. The third fills the exact range cache before alternating edits at
the beginning, interior and clipped last block. It tests both repeated
positions and duplicate writes within a batch.

All 2,594 returned pairs across both evaluators matched the oracle on
receipt and after release of the engines. Mutators returned None. The
previews cover every movement in the 67-item array. Repetitions through
2⁶³ − 1 have exact counts and boundary records, but omit interior records
beyond the preview limit. This audit cannot rule out a defect observable
only with a different contribution or state graph.
