# Daily floor finish maintenance board

A facilities supervisor reviews cosmetic wear across 16 office buildings.
Each has eight floors with 20 floor finish zones per floor. A zone's
position is its permanent ID. Its priority is a wear grade from 0 to 100
multiplied by a fixed traffic weight from 1 to 4. The board lists the 24
highest priorities, breaking ties by smaller ID.

## Five days of reports

Each day starts with a survey of one rotating floor per building. Crews
regrade all 320 surveyed zones and choose the two most worn on each floor
for touch-ups using the local wear grade. The regional board uses weighted
priority across all floors. Six daytime refreshes each carry up to five
spot reports, including a scheduled poll without changes. The closing
survey updates the same floors and records completed touch-ups. Some
inspections confirm existing grades. All observations are synthetic.

`cases(seed)` returns one named job containing the initial score tuple,
the board size and the ordered batches. Each batch contains distinct
pairs of ID and replacement score. The generator uses a local random
source. The board receives only the current batch.

## Manual ranking

`special(initial, k)` copies the scores. Each `apply(batch)` commits every
change and returns an immutable tuple of the leading IDs. On the first
call it sorts all IDs after the updates and retains up to twice the board
size. The last retained score and ID define a boundary. The board keeps
every ID with a higher score or an equal score and no larger ID.

Each edit updates the stored score and membership against that fixed
boundary. While at least k IDs remain above or at the boundary, every
omitted ID ranks below all of them. If fewer remain, the board rebuilds
from all scores. Otherwise it can rank just those retained, first ordering
them by ID and then using a stable descending score sort. When trimming
the reserve it records the new boundary. Changes strictly below the old
kth score cannot affect the answer, so a refresh can reuse it even after
updating reserve membership.

For N zones, setup copies N scores and the first request includes an
O(N log N) sort. A batch of B edits takes O(B) expected membership work.
Reranking M candidates costs O(M log M). A burst can temporarily admit
many candidates or exhaust the reserve and require another full sort.
Storage is O(N) per board beyond returned answers. Empty polls after
initialization reuse the previous tuple. The method accepts arbitrary
valid integer priorities and requires no knowledge of the scoring formula.

Run `python3 -B check.py` here with Python 3.10 or newer. It checks every
reply against a full stable sort, including ties, depleted reserves, full
replacement, interleaved boards and retained replies.
