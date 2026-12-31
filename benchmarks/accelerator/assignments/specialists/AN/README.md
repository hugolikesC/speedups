# Counting a carousel shift in pairs of turns

Each turn packs the current front load, then swaps the two bin settings.
Two turns restore the starting order and pack exactly one load from each
bin. Multiply the sum of the settings by the number of complete pairs.
If a turn remains, add the original front load and swap the settings once.

Every newly packed piece contributes two seconds. Every turn adds five
seconds for rotation, even with an empty bin. Add these increments to the
two incoming counters independently. This preserves any previous time
adjustment and handles signed starting values, including opposite loads
that cancel over a pair.

The formula assumes fixed settings, timely refills and a whole number of
turns from zero through 10¹⁵. It uses a fixed number of integer operations
and temporary values. The bit lengths grow at most logarithmically with
the turn count.

The checks compare short shifts with the literal loop. For long shifts,
they reconstruct one turn from five observations and compose that affine
map by repeated squaring.
