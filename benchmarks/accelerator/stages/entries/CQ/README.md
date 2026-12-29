# Catalogue page thumbnail capacity

A print planner needs the number of complete thumbnails that fit in the image section on each page. The artwork stays upright in a rectangular grid. The available spans already exclude margins, captions and headers. Gutters separate neighboring thumbnails, with no extra space required at the outer edges.

A record such as `0000000001-0001 468 108 012 648 144 018` starts with a ten-digit print job and a four-digit page number. The six three-digit fields give the available horizontal span, tile width and horizontal gutter, followed by the corresponding vertical measurements. All are whole points separated by single spaces. Tile dimensions are positive.

Here four columns use 432 points of artwork and 36 points of gutters, exactly filling the width. Four rows use 630 of the 648 available points. The section holds 16 thumbnails. Losing one point of width reduces the capacity to 12.

## Calculation

The preparation step removes the page identifier, leaving the layout shared by pages of the same design. On either axis, fitting a positive number of tiles requires one fewer gap than tiles. Adding one gap to the available span and dividing by the tile pitch, rounded down, gives the count. It also gives zero when a single tile would be too large. Multiplying the counts gives the page capacity.

The batch implementation keeps two dictionaries for the duration of the request. A repeated layout needs only a lookup after removing the identifier. On a new layout, the fixed field widths let the planner separate the horizontal and vertical specifications before parsing any numbers. Both dimensions use the same fitting rule, so a single table can reuse either count. Pages of different heights can share a column count even when every complete layout is distinct.

The synthetic records combine 256 choices on each axis. An odd stride modulo 65536 visits distinct pairs before cycling. Each page uses its position modulo the requested number of designs to select a pair. The calculation itself accepts any valid dimensions in the record format.

The tables grow with the distinct layouts and axis specifications in a batch. For short jobs or layouts with little in common, allocating, slicing and hashing keys may cost more than parsing the six fields directly.
