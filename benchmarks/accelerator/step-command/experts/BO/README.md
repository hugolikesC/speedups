# Summing planar arm dwell positions

The shoulder stays fixed. Let E be the initial elbow offset from the shoulder, F the vector from elbow to tip, and J a counterclockwise quarter turn. In command order the four sampled tip offsets are J(E+F), JE+F, −E+JF and −E−F. They sum to twice the difference between the first tip and the original elbow.

Both link vectors reverse after four commands. Each pair of groups therefore cancels all offsets. The solver adds four shoulder positions per group and one offset correction for an odd group count. It reflects the pose when needed, then executes at most three commands with simultaneous updates. Time and storage are constant.

This derivation requires the specified turn order and sampling after each motion. The generated shoulder coordinates have magnitude at most 809 millimetres and reach is at most 554. Starting from zero totals, even 10¹⁵ samples fit in signed 64 bits. Each returned integer has independent storage.
