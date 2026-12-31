# Summing conveyor inspections by camera setting

Five tray loads rotate one position to the right after each inspection. The top camera sees position zero and the side camera sees position two. Each adds its images per part times the current load, plus its calibration frames, to its own running total.

After q complete programs and r more inspections, each setting occurs q times, with one extra visit for the first r settings. Five settings bring every tray back to its original position between visits. Each camera can then multiply the setting’s contribution by its visit count.

For programs of three, four or six settings, repeated visits to one setting traverse all five trays before repeating. The visit order follows by rotating the initial trays by the program length. Each pair of offsets locates the two cameras’ starting trays in that order. Complete circuits contribute the sum of all loads. Prefix sums over two copies of the order cover every remaining interval, including wraparound.

A final rotation places the trays. Work scales with the program length, with constant extra storage for five trays.
