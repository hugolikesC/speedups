# Detail warnings in a monochrome pixel editor

The target is CI's `sensor` operation. In this application a record is a
horizontal scanline of a monochrome image. The editor suggests inspecting
the artwork at native resolution when at least half the rows contain
frequent changes between light and dark. This is a preview heuristic.
Vertical detail and the position of edges within a row are invisible to it.

Each pixel is a byte, either 0 or 255. The operation flags a row if the
mean absolute difference between adjacent values is at least 80. For a
48-pixel row this requires at least 15 changes across its 47 gaps. Each
frame applies all replacements in order and returns one Boolean indicating
whether at least 16 of 32 rows are flagged.

## Two editing sessions

Both jobs start with a synthetic landscape of white sky, a shaded hill
and a black foreground. The renderer uses ordered dithering with a 4 by 4
Bayer matrix. Each job has an initial decision and 15 edits to the picture.
Seeds control the terrain, shading and brush placement.

* In the ordinary session, an artist paints three clouds using five
  elliptical stamps each. Only scanlines that change after dithering are
  sent to the preview. Successive stamps can overlap.
* In the adverse session, the artist sweeps the global brightness from
  −112 to +128 in increments of 16. Each adjustment sends the entire
  raster, including any rows that remain unchanged.

The original operation compares successive readings in independent traces.
Here adjacent values represent spatial detail. Dithering and repeated
shapes can produce identical rows at different positions. The threshold
stays fixed while edits follow the brush or cover the entire picture.

## Specialist and limits

`special` classifies each distinct row on demand with a per-call LRU cache
of 128 classifications. It keeps a flag per position and adjusts the count
on every write, including repeated writes to one position. It never examines
later frames to decide the current one.

For binary pixels, count the byte pairs 0 followed by 255 and 255 followed
by 0 separately. Two occurrences of the same ordered pair cannot overlap.
The sum counts all changes, including both edges in a three-pixel stripe.
Multiplying by 255 gives the exact total difference. If intermediate
grays are present, the specialist sums actual differences instead. It
accepts the sensor operation with byte rows of any length of at least two.

With N initial rows, U writes, Q decisions and maximum width W, expected
work is O((N + U)W + Q) including row hashing. In addition to the input
and Q replies, the method holds N flags and up to 128 row keys and scores.
It pays for a lookup on every write, even when a decision is already clear.

Run `python3 -B check.py /path/to/trial.py` using Python 3.10 or newer.
The checks compare complete ordered replies and Boolean types against a
full recomputation and all three target methods.
