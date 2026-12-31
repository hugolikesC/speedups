# Rotating a window in a desktop layout preview

A display settings preview rotates one monitor and its window clockwise by a quarter turn per click. The monitor stays anchored at its upper left corner. Its desktop origin can be negative on a second screen. All lengths and positions use integer pixels, with positive y pointing down. The window includes its left and top edges and excludes its right and bottom edges.

A turn measures the new left edge from the old bottom gap and the new top edge from the old left gap. All four edges change together before the monitor dimensions swap.

Two turns reflect both axes about the monitor centre. Four restore every field. Consequently even at 10¹⁵ ticks there are only four possible transformations. Coefficients have magnitude at most two and offsets are zero.

The model preserves the window rectangle without accounting for taskbars, display scaling or overlap with other monitors.
