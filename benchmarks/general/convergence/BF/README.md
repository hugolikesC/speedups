# Carton sorter modes and output lanes

A production dashboard reconstructs the last display for each sorter from
an initial snapshot and a chronological event log. Packed cartons rotate
through four output lanes. A carton diverted to rework leaves the next
lane available. The display reports the selected feed mode, the last
carton outcome and the next lane.

The state is `12 * mode + 4 * outcome + lane`. Modes 0, 1 and 2 mean hold,
single feed and automatic feed. Outcomes 0, 1 and 2 mean no result since
reset, packed and diverted. Lanes are numbered 0 through 3.

| Byte | Recorded event | Display change |
|---|---|---|
| 0 | Packed | Set outcome to packed and advance one lane |
| 1 | Diverted | Set outcome to diverted |
| 2 | Restart | Set hold, no result and lane 0 |
| 3 | Hold selected | Set mode to hold |
| 4 | Single feed selected | Set mode to single feed |
| 5 | Automatic feed selected | Set mode to automatic |
| 6 | Backward correction | Move back one lane |

Lane changes wrap modulo four. Each event leaves the other fields intact.
The log records completed actions. A carton can finish after a mode
change, so every reported outcome counts regardless of the selector.

## Histories and reconstruction

Each seed generates 24 histories of three shifts with four or five lots
per shift. Each lot contains 200 to 340 production cartons, with a
diversion probability from one to five percent. Lot changes can include
a lane correction and a single sample carton. At each shift handover the
sorter has an even chance of restarting. A restart is followed by at
least 800 production cartons before the next handover or the end of the
log. Some recordings end during a changeover.

The specialist locates the last restart with a byte search. It starts
from that reset state or the supplied initial state. In the remaining
log, the last selector and last carton determine their fields independently.
If either is absent, its field stays unchanged. The lane advances by the
number packed minus backward corrections. For example, starting at state
10, the events `0 2 4 0 0 1 6` finish in single feed with a diverted carton
and lane 1 next, giving state 21.

The searches and counts take linear work in the worst case and use
constant extra space per history beyond the answers. They rely on this
table's independent field updates. A machine that conditionally routes
cartons based on the current mode would need a different rule.

Run `python3 -B check.py` here with Python 3.10 or newer. It compares the
specialist with chronological replay for both seeds, all sequences up to
three events from every state, empty inputs and a maximum-length log.
