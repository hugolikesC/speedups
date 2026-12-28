# Live golf leaderboard hole statistics

A tournament dashboard shows the number of posted scores and total strokes
for each of 18 holes. Dividing the total by the count gives the mean for a
hole with at least one score. Keeping the two integers avoids rounding during
updates.

## Snapshots

Each scorecard occupies 18 consecutive bytes in hole order. Zero means
unplayed. Every other byte is a stroke count. The feed contains whole
leaderboards in current standings order, without entry identifiers or edit
positions.

Two groups of four start at each hole. The 36 groups report in a shuffled
order on each of 18 turns. After every 12 reports the board ranks entries by
strokes relative to par, then by more holes completed, then by the original
entry order. A change in rank moves a complete scorecard. Each seed produces
54 snapshots of 144 cards, totaling 139,968 bytes.

## Summary and concatenation

`scan(data)` returns the byte length and 18 ordered pairs of posted score
count and stroke total. It reads every eighteenth byte for each hole.
A partial final card contributes exactly the bytes present. Empty input
gives a zero length and 18 zero pairs. For example, a three on hole one,
17 zero bytes and a five give two posted scores and eight strokes on hole
one.

`merge(a, b)` rotates the right summary forward by the left byte length
modulo 18 before adding the counts and totals. This restores each byte's
position even when a cut splits a card. Successive rotations add modulo
18, so either grouping of three fragments gives the same result.

## Manual implementation

`special()` returns a reader with `apply(data)`. On a changed snapshot it
extracts each column, deletes zero bytes with byte translation and uses
the remaining length and sum. An exact repeat can reuse the previous
immutable reply. The reader retains one snapshot and one reply. Both a
full comparison and a fresh calculation can require linear work. Reordering
cards leaves the statistics intact, but identifying such a change from
the raw bytes alone still requires inspection.

Run `python3 -B check.py` with Python 3.10 or later. The checks cover both
seeds, arbitrary binary data, partial records, all pairs of fragment
offsets modulo 18, separate readers and retained answers.
