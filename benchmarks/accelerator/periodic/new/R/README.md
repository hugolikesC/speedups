# Color echoes in an additive composite

A compositor repeats a sequence of color treatments on a single pixel to build a light trail. The first three state values hold the current layer in red, green and blue order. The last three hold the accumulated composite in the same order. Both start in integer linear light units with a nominal range of zero through 4,095.

Each tick rotates green into red, blue into green and red into blue. The compositor adds signed tint offsets, then adds the resulting layer to the composite with an exposure weight from one through four. The adjusted layer feeds the next pass. No clipping, rounding or display conversion occurs.

Rotation preserves the largest absolute channel value. Offsets add at most eleven units per pass, so the layer grows at most linearly and the composite at most quadratically.

Run `python3 -IBS -bb check.py` for independent matrix and hand checks.
