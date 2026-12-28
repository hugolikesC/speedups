# Most viewed upcoming transit departures

A transit information board highlights the next departures drawing the
most requests for live travel information. Each scheduled trip has a
permanent ID equal to its position in the day's timetable. The board
includes trips due in the next 30 minutes, strictly after the current
minute. Their scores count synthetic page views over the last five
minutes while listed. A zero means listed with no views. A score of
−1 marks a trip outside the window.

## Input and replies

`cases(seed)` returns one job containing the initial scores, the number
of places on the board and a tuple of updates. The generator schedules
33–41 trips on each of 72–96 lines. Four trunk lines draw heavier traffic.
Interest rises near departure. Every minute, old views expire, newly
listed trips start accumulating views and departing trips leave the board.
Requests between minute boundaries can have no changes.

`special(initial, k)` constructs an independent board. Its `apply(batch)`
method receives distinct IDs paired with replacement scores. It commits
the entire batch before returning a tuple of exactly k IDs in descending
score order, smaller ID first on ties. An empty batch reads the current
board. No timetable, line classifications or future updates are supplied
to the board.

## Manual implementation

For N trips, store all scores and a dictionary of nonnegative entries.
Use the integer key `ID - N * score`. A one-point increase outweighs any
ID difference, so ascending keys put the best score first. Equal scores
stay in ID order. The remainder modulo N recovers the original ID.

When at least k entries are nonnegative, sort just those keys and decode
the first k. Otherwise use a stable full sort of IDs, which also handles
arbitrary negative scores and a board as large as the entire timetable.
For instance, scores `(-1, 3, 3, 0)` with two places give `(1, 2)`.
Setting trip 1 to −1 and trip 0 to 3 yields `(0, 2)`.

Setup and storage are linear in N. For B replacements and A nonnegative
scores, an ordinary refresh costs O(B + A log A + k) with average
dictionary costs. A repeated empty request reuses the last immutable
reply. A dense active set or a shortage of eligible trips can require
sorting the whole timetable. After many removals, dictionary iteration
can also visit slots left by former entries. The synthetic counts model
requests for travel information.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare
every reply with a stable full sort, interleave two boards and retain
earlier answers. They include both seeds, full replacements, ties,
extreme scores, empty reads and transitions across the active threshold.
