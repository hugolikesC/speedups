# Packing tiles by course for a mosaic

This application uses the `load` operation from trial L. A workshop bags tiles by glaze for each horizontal row, or course, of a mosaic. A rectangle contributes its width in tiles while the requested course lies between its bottom edge, inclusive, and its top edge, exclusive. Each reply lists all glaze counts in palette order, including zeros.

## Designs and requests

The ordinary job packs a new panel from bottom to top. It requests all 72 courses across ten vertical strips and eight glazes. The adverse job handles repairs on a wall 288 courses high with sixteen strips and sixteen glazes. Three repair tickets each request three consecutive courses. Tickets stay in arrival order and can overlap. Building a complete wall index for nine requests can waste work.

The generator changes the glaze at each boundary within a strip. Strip widths range from three to ten tiles. Heights range from six to sixteen courses on the panel and eight to twenty-eight on the wall, shortened at the upper boundary. These intervals describe a spatial partition. One rectangle ends exactly where another begins, so counts across all glazes must sum to the same width on every course.

## Application specialist

The specialist measures the coordinate span from the input rectangles. It knows the number of requests and processes their values in order. It creates a grid if one counter per glaze and course, including a final boundary, takes at most 65,536 cells and no more cells than a direct scan would make rectangle visits. Each rectangle adds its width at the bottom and subtracts it at the top. Prefix sums give complete counts for each course. The final table and intermediate grid both take space.

For larger grids the specialist groups consecutive rectangles wherever the next bottom equals the preceding top. Within each run the upper edges increase. A binary search for the first upper edge above the requested course identifies the sole active rectangle if the course is in range. This also works for arbitrary rectangle order because each break in adjacency starts a separate run. A shuffled input can leave many one-rectangle runs to check per request. Both paths build their data inside the call.

Run `python3 -B check.py PATH_TO_TRIAL_PY` with Python 3.10 or later. The check draws individual tiles for both seeds and compares the resulting counts against all four methods. It also tests shared edges, overlapping rectangles, large gaps between coordinates, reordered rows, repeated queries and empty inputs.
