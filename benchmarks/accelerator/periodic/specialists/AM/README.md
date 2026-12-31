# Feed-line endpoints by mass balance

The state records grams in the grain hopper, grain pan, premix hopper, premix cup, common bin and packed output. The specialist assumes the same three gate movements each cycle. Starting values and delivery amounts may have either sign.

Write G and P for grain and premix delivered per cycle, H for premix delivered on strokes two and three, and S for the initial sum of all six fields. The first discharge packs everything initially present except the original premix hopper contents. Those contents enter the cup with the first premix delivery.

After every discharge, grain deliveries three, two and one occupy the hopper, pan and common bin respectively. The premix hopper holds H. From the second discharge onward the cup holds P. Each old gram moves to exactly one destination. Subtracting these five live inventories from total mass after q complete cycles therefore leaves S + (q − 1)(G + P) − H packed for q ≥ 2.

The remaining zero, one or two strokes use explicit formulas. The number of integer operations and temporary values is constant. Integer widths grow with the result.
