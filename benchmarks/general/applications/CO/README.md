# Live archery qualification standings

The display lists the 32 leading entries across several venues. A higher
total ranks first. Equal totals favor the smaller registration index.
After each update the display must show the entire ordered list, including
when the refresh brings no changes.

## Scoring sessions

`cases(seed)` returns one job containing initial scores, the number of
leaders to show and successive batches of replacement scores. The initial
tuple gives each entry its zero-based index. Each batch contains at most
one update per index. Scores in an update are absolute totals.

The synthetic qualifier has 20–28 venues with 48 entries each. Each entry
has a scoring level from 6 to 10. A shot varies by up to two points from
that level, capped at 10. An end consists of three shots. Four ends have
already been posted when the display opens.

Six further ends each produce seven reporting windows. Some venues post
individual results throughout the windows, concentrated near the middle.
Others upload an entire sheet in one of the three middle windows. A
small batch of one-point revisions follows each end, then a refresh with
no new results. These bursts, quiet periods and corrections repeat as
the standings change.

## Manual implementation

`special(initial, k)` copies the scores. The first `apply(batch)` ranks all
entries after applying the replacements. Subsequent calls use the old
last qualifier's score and index as a cutoff. The candidates are the
previous leaders and any outsiders whose new totals place them ahead
of that cutoff. An unchanged field of leaders can reuse its answer
if no outsider crosses the cutoff.

For example, if index 19 is last with 82 points, a new total of 82
qualifies index 7 for consideration and leaves index 23 behind. The
implementation sorts candidates by index and then stably by descending
score. Every omitted entry ranks behind the old cutoff. If the new last
candidate in the leading group still meets that cutoff, the answer is
complete. A correction that pushes it below the cutoff triggers a full
ranking. This handles arbitrary score decreases.

Setup copies N scores. Processing B replacements takes O(B) before
ranking. With J new candidates, sorting costs O((k + J) log(k + J)).
A full sort costs O(N log N) and uses O(N) working space. When the display
covers at least half the field, the implementation uses a full sort on
each nonempty update. Frequent demotions can also cause repeated full
sorts. Each board keeps only its scores, display size and latest answer.

Run `python3 -B check.py` with Python 3.10 or later. It checks each batch
against a stable full sort, including ties, score extremes, empty refreshes,
interleaved boards and saved replies.
