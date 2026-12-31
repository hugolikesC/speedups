# Counting new pixel draws on a departures display

A terminal sign scrolls departures and service notices in opposite directions across two bands of a 1,024 by 96 pixel panel. One tick renders one frame. Each band follows an integer cadence, and their combined sequence repeats every ten frames.

The state stores the two source positions in pixels for each of three buffers, newest first, then the total pixels drawn. Initial rendering fills all three buffers. To refresh the oldest buffer, advance the newest positions and shift the old images to preserve their overlap. Each band adds its height times its newly exposed width to the total. Copied pixels cost no draws.

At most nine columns change per band. After two updates the older positions also derive from the initial newest pair. Their common coordinates cancel in the width calculation, so composed offsets grow at most linearly. The model assumes continuous content without clipping or edits.
