# Office lighting maintenance board

A maintenance planner displays the next 24 lighting zones to consider for
routine service across twelve office buildings. Each building has eight
floors with 24 zones per floor. A zone's position in the initial score
tuple is its permanent ID.

Priority equals operating hours since service minus the 2,000-hour service
interval, plus 3,000 points for an open lighting report. Negative scores
are valid. The board lists higher priorities first and resolves ties by
smaller ID. It returns exactly the requested number of IDs even when some
zones have yet to reach their service interval.

## Four days of activity

Each day starts with two regional uploads of meter readings. Zones on a
floor share a base schedule with small differences in hours. Later updates
open reports in one building or close work from a district route. Service
clears the report and resets operating hours. Crews select from reported
or due zones in their district independently of the board. Three unchanged
refreshes per day still require complete replies.

Each of the 48 requests contains distinct IDs and replacement scores.
Only the initial scores, board size and batches enter the workload. The
synthetic hours and report flags are used only to generate the updates.

## Manual implementation

`special(initial, k)` copies the current scores. Each `apply(batch)`
processes the complete batch before returning an immutable tuple.
For example, if zones 3 and 10 tie for the lead and the board has two
places, the answer is (3, 10). Raising zone 10 above zone 3 changes that
answer to (10, 3).

When twice the board size is smaller than the zone count, the first
request selects the top 2k zones with a heap. The last selected score
and ID define an inclusive cutoff. Keep every zone that meets that cutoff
in a dictionary. A higher score qualifies, as does an equal score with
an ID no larger than the cutoff ID.

Each edit updates the score array and adjusts membership. If no candidate
changes, the old reply remains valid. If at least k candidates remain,
every omitted zone ranks below every candidate, so sorting just the
candidates suffices. A pool larger than 2k is trimmed to 2k with a new
cutoff. If fewer than k remain, select again from all scores. For boards
covering at least half the zones, use a stable full sort instead.

The array and candidate pool take linear space in the number of zones.
Each batch costs a pass over its edits. A changed pool of p candidates
takes O(p log p) work to sort, plus O(k) to form the reply. Reselection
takes O(n log(2k)) work for n zones. Large changes can temporarily admit
most zones, and repeated demotions can force frequent reselection.

Run `python3 -B check.py` here on Python 3.10 or newer. It compares every
reply with a stable full sort, interleaves two independent boards and
rechecks saved replies. Cases include ties, negative and extreme scores,
empty batches, bulk replacements and board sizes from one to all zones.
