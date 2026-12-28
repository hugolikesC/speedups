# Count night shift starts on a packing line

This application uses the `shutter` operation from target N. A plant assigns each unit to the crew on duty when packing begins. For every order, report how many units start on the night shift and the clock time when the next order can begin. Work that spans a shift change belongs entirely to the starting crew.

Each clock day has 86,400 seconds. The night shift runs from 22:00 inclusive to 06:00 exclusive. The first unit starts at the supplied clock time. Each unit occupies one full cycle, including the last one in an order. Production is continuous with no separate changeover time or clock adjustments.

## Two plans

Both plans start at the same randomly chosen second. Each order has its own constant cycle time. Order sizes and cycle times are drawn independently within the listed ranges.

| Plan | Orders | Order size | Cycle per unit |
| --- | --- | --- | --- |
| Ordinary | 16 | 20 to 100 cases of 12 | 30 to 150 seconds |
| Adverse | 96 | 1 to 11 custom units | 15 to 45 minutes in whole seconds |

Using the midpoints of the ranges, both plans cover twelve days. The actual duration varies. In the camera example the sample spacing is a substantial fraction of the period. Here successive starts are seconds or minutes apart within a daily cycle. An entire order can fit in one shift. Small custom orders leave few starts over which to spread any setup per order.

## Counting by shift

`special` uses the supplied period, clock and order records. It reduces cycle length modulo the period, which preserves every start on the clock. It counts the remainder of the shift that opened most recently, then visits later openings through the final start of this order. A whole-day cycle puts all starts at the same clock time.

For positive reduced spacing `s`, the starts occur at multiples of `s` relative to the first unit. Clip each shift to the order and let `a` and `b` be its first and last included seconds. The count in this interval is `b // s - (a - 1) // s`. Subtracting the count through the previous second includes a start exactly at opening. The function carries the next clock forward and stores only the ordered output and a few integer variables.

The work depends on the number of shift openings crossed after reduction. A spacing just below one period can require almost one visit per unit. The method assumes an exact cycle and a single contiguous shift interval per record. Variable cycle lengths require new records.

Run `python3 -B check.py path/to/trial.py` with the reviewed target file. The check replays each start against clock boundaries and verifies the full ordered answers and their types.
