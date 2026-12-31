# Counting departures on a shirt folding line

The first three rows to finish are already at banding, hem and sleeves,
in that order. After these rows leave, consecutive pairs of departures
contain one load from each feed tray. An unmatched departure uses the
initial incoming tray. The final tray order depends on the parity of the
tick count. Once the line has filled, the sleeve and banding counts both
equal the second tray count, while hem equals the first.

For idle capacity, count the work already invested in unfinished shirts.
Each shirt at hem has used one slot and each at banding has used two.
The occupied slots over a run equal three per completed shirt plus the
change in this unfinished work. Subtract occupied slots from three times
the lane count times elapsed ticks.

This uses a fixed number of exact integer operations, including for signed
initial states. It assumes three stages and strictly alternating trays.
Run `python3 -IBS -bb check.py path/to/workload.py` for literal checks and
independent matrix composition through 10¹⁵ ticks.
