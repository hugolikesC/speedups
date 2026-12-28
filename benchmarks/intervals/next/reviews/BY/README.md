# Auditing cached intervals with an editable print queue

A print preview places strips on sheets of 13 rows. Each strip has a tag,
a height and a flag that can force a fresh sheet. Strips can span sheets.
A query starts at a specified row and returns the final row plus an ordered
trace of absolute job positions, tags, incoming rows, padding, heights and
flags. Repeating a strip keeps its original position.

The reference calculation uses a continuous paper cursor. It rounds up to
a sheet boundary when requested and records each placement directly.
The two engines receive callbacks that track only the current row and
concatenate traces. Items and contributions are immutable and unhashable.
They reject comparisons and truth tests. Each reply must match the oracle
in value, order and exact types, including Booleans and integer fields.
The audit checks mutator returns and rechecks saved replies after releasing
the engines.

## Failure modes exercised

- An ordinary preview alternates template revisions, excerpts, duplicate
  full previews, repeated strips and cache clears.
- A 67-strip queue with eight-strip blocks leaves a three-strip final
  block. Edits recur at positions 0, 7, 8 and 66. A later write inside
  the previously fixed gap is followed by a partial read and another
  write before the next full preview. Losing the first invalidation
  would leave stale placements. The test also moves neighboring edits
  across block boundaries, overwrites positions in one batch and changes
  one position in every block.
- For counts through 2⁶³ − 1, a compact report records the count, total
  rows advanced, sum of each advance times its zero-based visit number,
  and sum of absolute positions. The first feed can have unique padding.
  All later feeds of the same strip have equal length d, giving a weighted
  sum of d × n × (n − 1) / 2 for n visits. This checks the ordered join
  independently of power tables. The test visits 23 positions and issues
  70 counts at one position before editing it.

## Replay

After reviewing both modules, run
`python3 -B audit.py PATH_TO_INTERVAL_PY PATH_TO_CANDIDATE_PY`.
The script exits unsuccessfully on a mismatch.

| Schedule | Queries | Repeats | Replacements | Clears |
| --- | ---: | ---: | ---: | ---: |
| Ordinary | 61 | 20 | 20 | 2 |
| Gap edits | 59 | 9 | 21 | 1 |
| Roll totals | 4 | 107 | 2 | 2 |
| Six boundary sizes | 52 | 20 | 26 | 6 |

Both engines matched on all 412 calls apiece. All 664 saved replies
matched again. These checks cover selected valid schedules. They do
not prove correctness for every callback. Alternating initial rows on
a queue without forced breaks changes the incoming row at every gap.
A cache retaining only one incoming row per gap can then miss on every
full pass, even when the gap contents stay fixed.
