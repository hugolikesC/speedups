# Pricing circular artwork by counting tile centres

Completing the square in each supplied test gives a squared horizontal distance limit. Subtract one from the strict core limit to leave the boundary in the rim. A negative limit covers no tiles. Otherwise twice its integer square root plus one counts the centre and both sides, including a single tile at tangency.

For positive widths both discs fit horizontally. The centres are at 44 and 68 percent of the width and the radii at 32 and 10 percent, all rounded down. The row height never exceeds the outer radius. Empty rows return zero.

Start with background pricing, switch the outer count to rim pricing, then switch the core to fill. Foil adds independently. This takes at most three integer square roots. Clipped or differently nested designs need separate treatment.

Checks cover all 28 height choices. An independent search locates each quadratic minimum and both boundaries through width 10¹⁵.
