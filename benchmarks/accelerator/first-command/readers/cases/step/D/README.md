# Failures near the end of a schedule

The smallest document uses one field, one matrix and zero ticks. The signed example mixes all four JSON whitespace characters and uses negative zero in the state, a matrix and the tick count. Two larger schedules fill all 256 rows with position-specific entries. One uses the maximum tick count. The other distributes whitespace across separators to reach exactly 128 KiB.

The malformed inputs share all but the final few tokens of a valid document. One loses the closing bracket. Another writes the final coefficient as -01. Both fail JSON decoding. A short final row and a 512-digit tick count decode successfully but violate the schema.

Run `python3 -IBS -bb check.py` to verify complete decoded lists, integer bounds, error locations and repairs without running any schedule.
