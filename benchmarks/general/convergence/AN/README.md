# Halftone carry at a raster crop boundary

A print preview needs to render a horizontal crop with the same dot pattern
as the full page. For a rasterizer that carries unused ink to the next pixel
in a row, restarting at the crop edge can move the dots. This job recovers
the carry at that edge without storing any dots to its left.

Each history contains the starting carry and the grayscale coverage bytes
before the crop. Rows run independently from left to right. Coverage 0
requests no ink and 255 requests a full dot. Add the sample to the carry,
emit one dot if the total reaches 255, and subtract 255 when a dot is
emitted. The carry remains between 0 and 254. Return one final carry per
row, preserving input order.

For example, a carry of 200 followed by samples 90, 0, 255 and 20 passes
through 35, 35, 35 and 55. The first and third pixels emit dots. The crop
starts with 55 units of unused coverage.

## Test chart

The generator produces 48 row prefixes from a synthetic chart with a
shaded horizontal ramp, six flat tint bars and white gaps. Each row
starts with a separately chosen phase to stagger the dots. The seed
controls the bar width, the gap width and the initial phases.

## Exact reduction and limits

Each transition adds a constant modulo 255. It permutes the 255 states.
Even white and solid ink preserve the previous carry. Two different
starting carries stay distinct through every common sequence of pixels,
so no suffix can determine the answer independently of the starting state.

The specialist sums each row's bytes, adds its initial carry and takes a
single remainder. Every emitted dot removes a multiple of 255, which
makes the result exact. The method reads every sample and needs one
accumulator per row being processed, plus the returned tuple. It assumes
this specific transition law. It cannot recover individual dot positions
from the total or model error distributed to neighboring rows.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare
literal table replay and the specialist with an independent dot emitter,
including both seeds, all single transitions, empty inputs, long rows,
persistent state differences and retained replies.
