# Restoring the load display on a transit route

After reconnecting, each vehicle sends its last saved passenger count
and the ticket scans recorded since then. Replay each log in arrival
order and return the final displayed count for every vehicle, in input
order. The display is an estimate. It clips the count to the range 0
through 180 after each scan, even when records are missing or duplicated.

## Event format

An event represents one single or group ticket. Codes 0 through 7 add
one through eight boarding passengers. Codes 8 through 15 subtract one
through eight passengers leaving the vehicle. All 181 counts are valid
initial states. No event explicitly resets the display.

For example, starting at 177, eight single boardings bring the display to
180. Three passengers then leave, giving 177. Applying a single net change
to the initial count would incorrectly give 180.

## Batches and replay

Each seed generates 32 independent journeys covering 20 to 28 busy stops
apiece. At each stop, the exit and entry readers report long runs of
single tickets. Each run ends with two to six irregular scans that can
include groups and movement in either direction. Both flows share a
volume estimate for that stop. All journeys use the same transition table.

The specialist replaces each disjoint run of eight single boardings with
one boarding event for eight people. It does the equivalent for exits.
Consecutive moves in the same direction can only hit one boundary, so
clipping at each move gives exactly the group result. Neither replacement
crosses a direction change. The remaining events use the supplied table.

This shortcut requires the stated group semantics and a final count only.
It would lose intermediate readings and would be invalid if an oversized
group were refused as a unit. The two byte replacements and replay take
linear work, with temporary storage bounded by the longest log. Short or
mixed runs can leave little work to combine.

Run `python3 -B check.py` in this directory with Python 3.10 or later.
