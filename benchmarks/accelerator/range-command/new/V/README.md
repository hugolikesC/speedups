# Wire lengths for stepped light displays

A workshop builds n displays with square bases ranging from 1 through n grid positions per side. Column (x, y) holds x + y + 1 lights, starting at height zero. Each light has its own wire from the bottom corner, routed along the grid axes. The three spacings and the extra wire for connectors are measured in millimetres. The order total excludes shared cables and cutting waste.

For side s, summing column heights gives s³ lights. Within each column, twice the sum of z equals the height times (x + y). Symmetry between x and y therefore makes all three coordinate sums equal. Summing the triangular numbers for z gives s²(s − 1)(7s + 1)/12 per axis. Summing both polynomials over the ordered sizes gives the two factors in the shortcut.

Four sums of a linear cost give a polynomial of degree at most five. Finite differences from six small orders independently check the formula at a trillion sizes, well beyond practical manufacturing quantities.
