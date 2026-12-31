# Total cable for a square patch panel wall

Each of n tiers has n panels and needs n(n − 1)/2 cables. There are n − 1 adjacent pairs per tier. More generally a gap of k positions occurs n − k times. Summing k(n − k) gives n(n − 1)(n + 1)/6, so the mean gap is (n + 1)/3 positions.

Every tier has the same pair count. Averaging the two vertical leads over the tiers gives twice the top clearance plus n − 1 tier spacings. The specialist reads the geometry from the expression and the common dimension from the bounds. It multiplies three times the mean cable length by twice the cable count, then divides exactly by six. Fewer than two panels require no cable.

This uses a fixed number of integer operations. It assumes square layouts, uniform spacing along each axis and one cable per pair within each tier. Checks use direct enumeration, finite differences and independent sums over adjacent blocks.
