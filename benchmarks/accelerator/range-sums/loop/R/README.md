# Gripper travel for a tile display

A sample showroom demonstrates every tile once. Tray 1 has one stack, tray 2 has two and so on. The first stack on each tray holds one tile, the next holds two and so on. Each demonstration moves the tiles above the target and the target itself to a handoff point, then restores them in reverse order.

The total counts millimetres travelled while carrying tiles. The stacks start level at the top. Each stack position adds one horizontal spacing to the initial reach. Each layer adds one tile thickness to the lift. Empty travel and tray changes are excluded.

For n positive, the four ordered indices split the interval from 0 to n − 1 into five nonnegative gaps. There are C(n + 3, 4) such splits. Symmetry gives every gap the same mean. Stack position spans three gaps and depth spans one. The specialist sums both trips using exact integers.
