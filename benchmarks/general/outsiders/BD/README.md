# Scoring an edited arcade replay

These workloads use target BD's `meter` operation for a rolling-ball game.
The replay editor shows the score and current bonus level after every edit.
A streak of center hits (`H`) pays 3 points for the first hit, 4 for the
second, 6 for the third and 9 for each later hit. A side pocket (`M`)
pays 2 and a miss
(`L`) pays 0. Either ends the streak. Other bytes represent idle ticks.
The bonus level is the trailing center streak capped at three.

For example, `H..HHH` scores 22 with level 3. Inserting `M` after the
first idle tick gives `H.M.HHH`, scoring 18 with level 3. Idle time and
clip boundaries do not interrupt a streak.

## Traffic

Each payload contains the operation, initial bytes and 18–21 edits. An
edit replaces a given number of ticks at a zero-based position in the
current replay with new bytes. The answer includes the initial pair and
one pair per edit, in order.

Both sessions begin with three 15–18 second segments sampled four times a
second. Throws in a recorded segment occur three to eight ticks apart.
Compared with a dense meter log, most positions carry no score and edits
follow events or clip boundaries.

* **Ordinary** edits correct individual outcomes, remove false detections,
  restore missed throws or adjust idle time. Corrections can place events
  closer together than the original recording.
* **Adverse** edits substitute alternate recordings for entire segments.
  The editor recalculates the start of each selected segment after earlier
  length changes. Each splice replaces roughly a third of the replay, so
  even immediate state convergence leaves many removed and inserted ticks
  to process.

## Specialist

`special` builds a translation table once per job. It removes idle ticks
and encodes each throw in one byte, 1 for a center hit and 0 otherwise.
Reading this as a big-endian integer puts the last throw at the low end.
Bitwise intersections with whole-byte shifts mark the ends of overlapping
runs of two, three and four center hits. Count 3 points per center plus
1 per pair, 2 per triple and 3 per four, then add 2 per side pocket.
The last bits of the single, pair and triple masks sum to the bonus level.

The method processes edits in sequence and rebuilds the masks from the
current bytes. It uses linear work and temporary space per replay scan,
including conversion to a multiword integer. A length change can also move
the suffix. Small local edits in long streams are a limitation. The mask
formula depends on these specific streak bonuses. The remaining BD codes
use direct compatibility scans.

Run `python3 -B check.py /path/to/trial.py` with Python 3.10 or later on
a reviewed BD source file. The check compares complete typed outputs on
both seeds, short exhaustive traces and boundary edits.
