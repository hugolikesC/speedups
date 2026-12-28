# Recover a packing station display from its event log

After a display reconnects, it needs the current operating mode and the
number of items in the open carton. Each history starts from its own
saved state. Results are the final states in input order. The display
does not need intermediate counts or the total number of cartons packed.

## Rules

A state is `13 * mode + fill`. The three modes are automatic (0), rework
(1) and hold (2). A carton holds 12 items. Counts stop at zero and 12.

| Event | Effect |
|---|---|
| 0, 1, 2 | Select the corresponding mode and keep the fill. |
| 3 | A line stroke adds one item in automatic mode only. |
| 4, 5 | A manual correction adds or removes one item in rework mode only. |
| 6 | A carton change clears the fill and preserves the mode. |

For example, state 25 is a full carton in rework mode. Events 6, 4, 3
replace the carton, add one item manually and record a line stroke.
The station is still in rework, so the stroke leaves the count at one.
The answer is 14.

## Traffic

`cases(seed)` generates 36 independent logs of 1,200 to 3,200 events.
After finishing the initial carton, each station packs 10 to 25 cartons
at a time with 12 strokes and a change per carton. It then pauses partway
through another carton. The line may keep cycling while that station
holds. Some pauses include a short series of manual corrections before
automatic packing resumes. The log can end anywhere in this sequence.

## Specialist

No individual event determines the whole state. The last carton change
does determine the fill at that point. Only mode selections affect the
mode, so the specialist searches backward for the latest selection before
the change. Each search can ignore anything earlier than a selection
already found. If none exists, the initial mode still applies.

Starting with the recovered mode and an empty carton, the specialist
replays the suffix through the supplied transition table. Without a carton
change it replays the whole history. Searches can scan the full log and
the suffix slice can copy nearly all of it. Worst-case work is linear in
the number of histories plus their total bytes. This shortcut depends on
mode changes being independent of the fill.

Run `python3 -B check.py` here with Python 3.10 or later.
