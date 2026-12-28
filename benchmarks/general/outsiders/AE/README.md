# Brush placement on a binary raster

This application uses target AE's `meeting` operation. An editor applies a
brush one scanline at a time, skipping a whole span if any pixel in it
already contains ink. Each row supplies a panel number, proposed horizontal
span and the existing ink runs on that line. The result is one Boolean per
scanline in panel order, then top to bottom. A true result permits painting.

Coordinates are integer pixel offsets. A span includes the left edge and
excludes the right edge. A brush covering pixels 2 through 4 can touch
the runs (0, 2) and (5, 6) without covering their pixels. Each scanline
is visited once, so painting a permitted span cannot affect another check.

## Workloads

Both cases use three 1024 by 48 panels. Within each panel a brush 9 to 17
pixels wide follows a straight path with a horizontal displacement of up to
192 pixels. Both cases use the same path and width for that panel.

- **Ordinary** rasterizes 96 rectangles per panel. Each is 3 to 14 pixels
  wide and 12 to 44 lines high before clipping. Marks persist across
  neighboring scanlines, with their order changing as rectangles begin
  and end.
- **Adverse** draws 24 to 72 independently placed marks of 1 to 3 pixels
  on each line. The position of a collision in the run sequence can vary
  even when the brush barely moves.

The source format stores maximal ink runs from left to right. Touching or
overlapping marks merge during rasterization. Unlike pooled bookings, these
intervals describe a fixed image with no overlap within a row. The number
and location of runs follow the drawing. All methods receive the same
encoded scanlines. Converting a pixel array to this format would require
a separate image pass.

## Specialist and limits

Binary search finds the insertion position for the brush's right edge
before all runs starting there. Later runs cannot intersect the brush.
Earlier runs have increasing right edges, so only the immediate predecessor
can determine whether any of them reaches past the brush's left edge.
With k runs this takes O(log(k + 1)) comparisons and constant auxiliary
space per row, besides the output. The search uses the stored order directly
and builds no separate index.

The predecessor test requires sorted disjoint runs. For example, an
arbitrary booking list could contain (0, 10) and (3, 4). A query (5, 6)
would miss the longer booking by looking only at the second. Short lists
and collisions near the front may favor a simple scan.

Run `python3 -B check.py path/to/trial.py` with Python 3.10 or newer.
The check compares complete ordered results against pixel sets on both
seeds, empty and boundary cases, and all five-pixel masks and spans in
both traversal orders.
