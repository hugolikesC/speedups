# Delivery stops at risk of missing receiving deadlines

A dispatcher sees the 24 stops with the least time to spare. Each score
is the projected arrival minus the receiving deadline in whole minutes.
Positive scores mean lateness. The board always fills its slots, even if
all stops are early. Stop IDs are fixed positions in the manifest.
Higher scores rank first, with the smaller ID first on ties.

## Traffic

`cases(seed)` generates a synthetic manifest of 128 routes with 28 stops
each. Stops on a route share an estimated delay. Each stop has its own
scheduled margin and a small forecast adjustment.

There are 56 requests. An empty opening request displays the initial
board. At minutes 15, 30 and 45 a network forecast replaces every score.
Other requests can be empty or adjust a run of one to eight stops on a
single route. The local adjustment can be positive, negative or zero.
A network forecast supersedes previous local adjustments. All messages
carry absolute replacement scores.

## Online control

Call `special(initial, k)` once. Each call to `apply(batch)` receives a
tuple of (ID, replacement score) pairs with no repeated ID, applies the
entire batch and returns an immutable tuple of the leading IDs. For
example, scores 4, 9, 9 and −2 give IDs 1 and 2 for a two-slot board.
Setting the score of ID 1 to 3 and that of ID 3 to 9 in the same request
gives IDs 2 and 3.

The constructor copies the scores. After applying the first batch, the
control selects up to twice the requested number of stops. It records
the last selected score and ID as a fixed boundary. Every later edit
updates membership using that pair, even if the stop that supplied it
has moved. All members therefore outrank all outsiders.

If the pool falls below k, select again from the whole manifest. If it
exceeds twice the initial pool size, trim by selecting from the pool
alone. Selection uses a heap for a small prefix and a full sort when
keeping at least a quarter of the candidates. Both start with increasing
IDs and preserve that order on ties.

Between selections, an edit with both scores below the previous board
cutoff cannot affect the displayed order. Otherwise the control checks
for a possible change and sorts the pool if needed. Returned tuples
remain valid after later requests.

For n stops, a batch of b edits normally needs O(b) score and set work,
plus O(k log(k + 1)) when reordering the bounded pool. A large batch can
temporarily grow the pool to n stops and require O(n log n) work. Repeated
drops among the leaders can force repeated full selections. Working
storage is O(n). The model assumes a fixed roster and does not assign
drivers, plan routes or alter deadlines.

Run `python3 -B check.py` here on Python 3.10 or later. The checks compare
every reply with a stable full sort, including empty updates, ties, large
refreshes, extreme scores, separate boards and retained replies.
