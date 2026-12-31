# Rotating a stamp cursor along a tile border

A tile editor previews a decorative border on an integer grid. The state
holds the cursor coordinates, the guide point coordinates and the number
of stamps placed. Both positions use cells, with positive y pointing up.

Each tick moves the guide right and rotates the cursor’s previous offset
from the guide by a quarter turn. The new cursor position is the moved
guide plus that rotated offset. Placing the stamp increments the count.
Each motif rises, crosses a level crest and descends. The schedule repeats
one to three motifs, each with its own turn direction.

Rotation preserves the squared distance between cursor and guide.
Translations add, so coordinates and counts grow at most linearly,
including across partial repeats. The preview reports the final position
and count. It assumes an unbounded canvas and does not test overlaps or
retain painted cells.
