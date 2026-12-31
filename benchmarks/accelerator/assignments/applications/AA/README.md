# Marking out a model staircase

A model maker draws a side elevation of a straight staircase for a shop window. All lengths are in millimetres. The station is the horizontal coordinate relative to the drawing origin. The initial height is the top of a plinth, measured from the floor.

Each tick advances one tread depth and raises the mark by one rise. Two posts run from the floor to the new mark, one on each side. Trim follows both stepped outlines. The cut list excludes the plinth, material thickness and cutting waste.

The post lengths form an arithmetic progression. After t ticks, the two sets of posts use t times the sum of the first and last heights. This makes post stock quadratic while the coordinates and trim grow linearly. Through 10¹⁵ ticks the largest transformation coefficient is at most t(t + 1) for positive t and fits in 100 bits.
