# Darkest visible faces in an isometric tile editor

An artist checking a scene for lost shadow detail can highlight eight tile positions at a time. The editor ranks each position by its darkest visible face in the rendered 16-shade preview. It keeps repeated copies of a tile separate. Equal grades favor the earlier position in the current view.

## Tiles and controls

Each item is an integer from 0 through 255. The low four bits select one of 16 materials. The high four bits record a drop to a lower neighbour in the north, east, south and west directions, respectively. Every tile has a visible top. The camera selects a pair of adjacent directions in clockwise order starting at north, east, south or west. A wall contributes only if its direction belongs to that pair and its drop bit is set.

All 65 fields are integers. Each named material selects one of 32 ink slots numbered from zero. The slots hold brightnesses from 0 through 255. The camera ranges from 0 through 3. The lighting selector ranges from 0 through 2 for day, sunset and dusk. Each lighting preset has a top offset and four directional offsets, all from −128 through 127. A frame replaces the indicated fields before scoring its positions.

The raw score adds the smallest visible offset to the linked ink's brightness. The second stage clips the result to a byte, divides by 16 rounding down and subtracts that shade from 15. Higher grades mean darker faces. For example, a brightness of 97 with a top offset of zero and a visible north wall offset of −32 gives 65 and grade 11. Rotating away from that wall leaves grade 9 if no other wall darkens the tile.

Relinking a material changes which ink subsequent evaluations read. Rotating the camera changes the visible wall controls, and switching lighting changes the entire set of offsets. Flat tiles need no camera setting.

## Workloads

Ordinary editing pans through four overlapping 16 by 12 views of a terraced scene. Each pass tries a colour, relinks a material, adjusts the new ink, turns the camera and changes the lighting. The adverse session imports 30 independently styled, uneven terrain patches. A single import can replace nearly every field and change the length and order of the tile list.

## Hand implementation

For fixed controls, gather the 16 linked brightnesses once. A slice of a clipped brightness ramp maps each possible ink through one face offset and the second stage. Byte translation applies this slice to the palette. Only the top and two visible wall directions matter. For both walls together the darker of the two single-wall blocks is correct for every material because the same offset ordering applies throughout the palette.

Repeating the blocks in wall-bit order builds a 256-byte lookup. Translating the current items produces one grade per position. Searching for grades from 15 down to zero, and forward within each grade, gives the exact tie order. Stop after eight hits. An unchanged grade sequence permits reuse of the previous answer even when the controls or items changed.

A general runtime could keep a table for a bounded item alphabet, refresh entries whose actual reads changed and compare the complete projected sequence before ranking. The palette factorization requires the specific shading rule. Table setup can dominate short views, and scanning once per grade is less attractive with many possible scores.

Run `python3 -B check.py` for fresh frame-by-frame sorting, an eight-frame hand example, all 256 tile codes under each camera and lighting combination, and retained replies.
