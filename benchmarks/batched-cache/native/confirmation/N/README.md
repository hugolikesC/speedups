# Ruler redraws and pen plotter export

Both workloads use synthetic geometry. During untimed setup, `cases(seed)`
builds request lists from two independent seeded generators. Unit conversion,
clipping and output encoding happen when a request is evaluated.

## Ruler redraws

A layout editor shows metric labels on a grid measured in sixteenths of an
inch. Each redraw requests 21 top labels from left to right and 13 side
labels from top to bottom. The view pans through ten frames at each of
three zoom levels. Tick spacing halves from four grid units to two to one.
Zooming preserves the centre.

In `n-ruler-redraw`, a signed grid coordinate is the entire ID. Both axes
use the same scale, so a label can recur on either ruler or on the next
redraw. Conversion returns an integer in hundredths of a millimetre. Each
grid unit equals 1.5875 mm. Halfway values round away from zero, so the
ID `-2` gives `-318`. Each seed produces 1,020 requests in 30 batches.

## Pen plotter export

A landscape A4 page crops a larger pattern of rectangular hatched patches.
One batch contains the parallel strokes of one patch in plotting order.
The pen reverses direction on alternate strokes. Each ID in
`n-hatch-export` records `x0,y0,x1,y1` in hundredths of a millimetre,
with the origin at the top left. The 24 batches contain 876
requests for seed 325741 and 890 for seed 918353. All strokes within each
stream have distinct IDs.

The evaluator clips the directed segment to the closed page rectangle.
It compares exact ratios before rounding each retained coordinate to the
nearest grid point, with ties up. It returns two ordered coordinate pairs
as four unsigned 16-bit big-endian integers in eight bytes. An invisible
stroke or a stroke reduced to one grid point returns `None`. This models
the centre line only. It excludes pen thickness, travel moves and device
I/O.

## Check

Run in this directory with Python 3.10 or later and the standard library.

```sh
python3 -B check.py
```

The check verifies both ordered inputs by digest and compares every answer
with decimal unit conversion or exact fractional intersections with the
four page edges. It also checks stroke reversal, pitch, zoom centres and
1,297 boundary segments.
