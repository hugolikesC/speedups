# Delivering workshop floor tiles from a corner

A tethered cart carries one tile per trip from the corner of a square workshop grid. It follows the grid lines to each tile position. The corner tile needs no travel. The calculation covers loaded trips and excludes the empty returns.

Rolling resistance is constant. Tether drag increases linearly with the length paid out. Both forces are measured in millinewtons. Each step multiplies the sum of the starting and ending forces by half the tile pitch in millimetres. This gives the exact work in microjoules under the linear model.

A trip of d steps contributes d rolling terms. The drag weights are consecutive odd numbers summing to d squared. Expanding the squared distance across rows and columns gives a fixed number of integer operations. The model ignores turns, slack and surface variation. Very large grids serve as arithmetic tests.
