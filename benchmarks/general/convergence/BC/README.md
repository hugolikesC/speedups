# Restoring parcel sorting lane status

A depot dashboard reconnects to controllers with snapshots taken at
different times. Each lane tracks the package at its scanner and whether
either of two destination chutes is full. Starting at the snapshot, replay
that lane's events in order. Return one final state per lane in input
order. An empty history keeps its initial state.

## State and events

The state is four times the package phase, plus 1 when chute A is full
and 2 when chute B is full. The five phases are empty (0), waiting for a
scan (1), assigned to A (2), assigned to B (3) and unreadable (4).
This gives 20 states. The transition table has one byte string per event,
indexed by the current state.

| Code | Effect |
| --- | --- |
| 0 | A new package replaces the current one and awaits a scan. |
| 1, 2 | A valid scan assigns A or B to a waiting or unreadable package. |
| 3 | A missed scan marks a waiting package unreadable. |
| 4 | A dispatch attempt clears an assigned package if its chute is open. |
| 5 | Manual removal clears the scanner. |
| 6, 7 | Mark A full or open, respectively. |
| 8, 9 | Mark B full or open, respectively. |

Other fields stay unchanged. A valid route persists through repeated
scans. A chute reopening permits a later dispatch attempt. No single
event resets the entire state.

For example, start at state 1 with A full and no package. Events
`0, 1, 4, 7, 4` give states `5, 9, 9, 8, 0`. The first dispatch attempt
leaves the package waiting for A to reopen.

## Traffic and manual implementation

Each seed generates 64 shuffled lane histories. Half contain 0–16 events,
16 contain 30–179, 12 contain 1,200–2,499 and four contain 5,000–8,099.
Most lanes start empty, with open chutes common. The simulation includes
missed scans, retries, manual handling and full chutes after deliveries.
Long logs cover many packages. These are illustrative traffic assumptions.

The specialist replays short logs directly. Above 64 events it searches
backward for the last arrival or, if absent, the last removal. Either
event overwrites the package phase. Each chute flag at that boundary is
determined by its last preceding sensor update, or the initial flag if
none occurred. After reconstructing both flags it replays the boundary
event and everything that follows using the supplied table.

The shortcut relies on package events leaving chute flags unchanged.
It makes a bounded number of byte searches and may copy a suffix.
Worst-case time and temporary space are linear in the history length.
Sparse sensor updates or long periods without arrivals can leave little
work to skip. The threshold is a heuristic.

Run `python3 -B check.py` with Python 3.10 or later for the two generated
cases, independent transition checks and comparisons with complete replay.
