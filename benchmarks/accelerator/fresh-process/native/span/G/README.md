# Range extrema and sums in blocks of 32

Ignore empty requests when finding the span to index. Empty ranges return the largest and smallest signed 32-bit integers and zero. If all nonempty requests match, one scan serves them. Short or sparse reads can bypass setup.

Each block stores its minimum and maximum. A sparse table combines adjacent groups of equal size. For the whole blocks between two endpoints, the largest fitting power of two covers at least half the interval. Placing that group at both ends covers everything. Overlap preserves extrema, while 64-bit prefix differences count each value once.

With fewer nonempty requests than blocks, scan both fringes and store sums at block boundaries. Otherwise store prefix sums and both directional extrema at every cut. Scan single-block ranges directly.

At most 131,073 cuts and 12 levels of at most 4,096 pairs are needed. Two distant clusters of requests can waste preprocessing on the gap.
