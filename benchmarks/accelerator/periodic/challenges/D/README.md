# Affine offsets depend on update order

Applying Ax + b and then Cx + d gives CAx + Cb + d. The second update transforms the first offset. Two reflections can therefore have identical linear parts yet move a value ten units in opposite directions when reversed.

These eight schedules include a reset, an exact inverse, a shift register and nearly cancelling offsets. Four end partway through a period. Those final steps must follow the complete periods.

Run `python3 -IBS -bb check.py` to compare a simulator with independent answers. Every case detects both summed and reversed offsets even when the linear product and final steps remain correct.
