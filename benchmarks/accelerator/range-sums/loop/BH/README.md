# Thread for rectangular embroidery borders

An embroidery planner considers every nonempty rectangle on an n by n chart. A border follows the outside edges of its cells. Horizontal and vertical stitches can consume different lengths of thread. Each border also needs two loose ends, covered by one allowance. All lengths are in tenths of a millimetre.

The loop selects inclusive cell endpoints on each axis. Every distinct placement counts once, even when two placements have identical dimensions. The total supplies the numerator for a mean thread estimate across placements.

On one axis, length w occurs n−w+1 times. Summing those frequencies gives n(n+1)/2 intervals. Weighting them by w gives n(n+1)(n+2)/6 cells. Each horizontal interval pairs with every vertical interval. Combining both sides in each direction and one allowance per pair gives a fixed number of integer operations.

The model assumes uniform stitch consumption within each direction and ignores corner reinforcement, knots and waste beyond the loose ends.
