# Gathering byte ranges with a strided buffer view

A sensor records eight bytes per frame. One channel occupies the two bytes at offsets 2 and 3. To extract that channel, a reader could join two-byte slices starting at offsets 2, 10, 18, 26, and so on. The same request has a compact description. Start at byte 2, treat each pair of bytes as a row and take every fourth row.

The reader in `experiment.py` discovers this layout from slice bounds alone. It needs no field names or sample values. It accepts an immutable tuple of integer pairs and an immutable Python bytes object. Each range includes its start and excludes its end. The start must be nonnegative and no greater than the end. The end cannot exceed the source length. The result must contain exactly the requested bytes in order, including repetitions and overlaps. The output and view dimensions must fit available memory and Python buffer limits.

## Finding the rows

The planner skips empty ranges and combines consecutive ranges when the next start equals the current end. It never sorts the requests. An editor can therefore describe a continuous selection as many tokens of different lengths and still get a single slice.

For multiple runs, the planner verifies a common width W and a constant signed distance D between starts. A zero distance means one slice can be repeated. Otherwise D must be a multiple of W. The reader takes a memoryview from the lowest start through the highest end, reshapes it into rows of W bytes and selects rows with step D divided by W. Each step moves exactly D bytes. A negative step begins at the last row, which lets an image processor reverse scanlines while preserving the pixels within each line. The reader copies the selected rows into the final byte string.

## Setup and reuse

Preparation checks at most K pairs for K ranges and reads no source bytes. A matching plan stores a fixed number of parameters and keeps no reference to the source. A miss retains a reference to the original tuple for ordinary slicing and joining. New contents with valid bounds can reuse the plan. Changed bounds require a fresh pass. There is no cache to maintain. For B buffers, the direct loop visits B times K pairs. With a matching plan, only the initial scan visits those pairs. Each call still processes the selected rows.

In the checked sensor example, five different buffers shared 1,024 ranges. All three methods returned the same 10,240 bytes in total. Direct slicing and joining also produced 10,240 temporary payload bytes. Joining views avoided those temporary bytes but created 5,125 views, one root and 1,024 slices per buffer. The prepared reader inspected 1,024 pairs once and created 20 views across the five buffers. Each call used a root, a subrange, a reshape and a row selection.

For five raster images with 2,560 pixel ranges each, joining views created 12,805 views in total. The prepared reader created 20.

These counts describe objects and payloads visible at Python operation boundaries. They exclude internal allocation and hardware traffic. They do not predict elapsed time. On a single buffer, discovery can cost a full traversal of the bounds. A long stride can also give poor cache locality.

## Where the layout breaks

The planner uses the direct method below four ranges. A three-byte field every eight bytes fails the divisibility check at the second pair. In another checked case, the last field had a different width. The planner inspected all 1,024 pairs before falling back to the same work as the direct method.

The programs in `trial.py` split interleaved motion measurements into station streams, extract glyph bitmaps from a font atlas in requested order and export circular event histories newest first. The ring reader splits each history at the write position and reads each part backwards. The adverse case expands indexed triangle positions. A change in vertex order near the end of a mesh tests how late the reader can discover that the stride varies.
