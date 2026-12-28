# Basketball possession clock

A scoreboard operator restores the possession clock at the end of each
independent event log excerpt. Each excerpt supplies its initial display
and a byte string in chronological order. The answer is a tuple of final
displays in that same excerpt order. A display is an integer number of
tenths of a second from 0 through 240. Each byte has one meaning.

| Byte | Action |
| --- | --- |
| 0 | Refresh the display while the clock is held. |
| 1 through 10 | Subtract that many elapsed tenths, stopping at zero. |
| 11 | Set 240 for a new possession. |
| 12 | Set 140 for a short possession after a rebound. |
| 13 | On retained possession, raise the display to at least 140. |

For example, start at 170 and apply 10, 13, 10, 10, 10, 13, 4. The first
retention leaves 160 unchanged. The second raises 130 to 140. The final
display is 136, or 13.6 seconds.

## Inputs and calculation

`cases(seed)` builds one transition table and 112 synthetic excerpts.
Their lengths range from 300 to 1,050 updates. Starts include ordinary
mid-play readings, readings near both limits and held endpoints. Running
updates can combine several tenths. Possessions vary in duration, with
bursts of held updates at stoppages. The excerpt may end during any action.

`special` searches backward for the last full set and any later short set.
Only events after the last set matter. With neither set, the initial
display applies. Of the remaining minimum adjustments, only the last one
is needed. Any time granted by an earlier minimum can only decrease until
that last adjustment, which guarantees 140 again. The specialist sums
elapsed tenths on each side of the last adjustment, excluding adjustment
codes, and clamps the final value at zero.

Searches and sums have linear worst-case work per excerpt. Temporary
slices can occupy space proportional to the longest excerpt. There is no
retained index. The calculation assumes this table and supports arbitrary
valid byte sequences, even if the simulator never emits them. It does
not recover intermediate displays or track a separate game clock.
Additional commands that increase time would require a new argument.

Run `python3 -B check.py` from this directory with Python 3.10 or later.
It verifies table semantics and compares complete answers against literal
replay, including empty histories, every single transition, repeated
minimum adjustments and long uninterrupted runs.
