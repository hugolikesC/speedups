# Two recent markers per drum lane

A silent preview scrolls three lanes past a stationary playhead. One tick advances one grid cell. Each lane stores the horizontal positions of its two most recent markers, newest first, in eighths of a pixel from the left edge.

Patterns have six or eight cells. Cell widths alternate to show uneven spacing. At an empty cell both markers move left by the cell width. At a selected cell the previous newest marker moves left into the older slot. A new marker appears at the playhead with an offset specific to that cell and lane. The prior older marker drops out.

Every lane receives a marker at least once per pattern. After two repetitions the display no longer depends on its initial positions. Each update copies at most one coordinate per output and adds a bounded offset. The preview omits clipping, interpolation and audio.
