# Estimating text width across order-book refreshes

An order desk previews a growing list in a fixed-width font. Each order contributes one padded heading and one padded detail line per item. The state tracks orders, items and the sum of formatted line widths in character cells, including the initial preview.

Each tick imports one batch. Counter, online and wholesale feeds repeat in that order. The screen refreshes after importing, so the new rows count immediately. The schedule includes their width in the last row’s constant term because all three rows read the previous state.

The initial preview uses at most 3,744 cells. A batch adds at most ten headings and thirty detail lines, increasing preview width by at most 2,440 cells. Counts grow linearly and cumulative width grows quadratically. Even through 10¹⁵ ticks all fields and composed coefficients fit within 111 bits.

This estimate assumes fixed basket sizes per feed, no wrapping and complete redraws.
