# Recovering two backdrop frames from the endpoint speeds

The camera changes speed before moving. With initial speed s and fixed ramp r, the first applied speed is s + r and the last is s + tr after t ticks. Pair the speed sequence with its reversal. Every pair has the same sum, so the total displacement is t times that sum divided by two. Division stays exact through stops and reversals. When t is odd the middle speed pairs with itself.

Removing the last speed gives the displacement through the preceding tick. Subtract both displacements from the initial positions, scaling by one for clouds, two for hills and four for trees. The first update overwrites every stored prior position. Zero ticks must preserve those fields even when they disagree with the initial speed.

The shortcut uses a fixed number of integer operations and no cached state. Displacements grow at most quadratically, so their bit lengths grow logarithmically for bounded inputs. This derivation assumes constant layer ratios and unwrapped subpixel coordinates.
