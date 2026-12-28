# Hourly rainfall map coverage

This application uses the `openings` operation from trial CU to check the
completeness of archived measurements. A map interpolates rainfall inside
triangles whose corners are gauges. An hourly estimate requires two
successive half-hour reports from **each** corner. A report of zero rain
is valid. A missing or rejected report is unusable.

A snapshot holds one 48-bit mask per gauge for a fixed 24-hour day.
Bit zero covers the first half hour. Each row lists the three gauge
indices of one triangle. Its output has bit t set when all six required
reports are usable starting at half hour t. Bit 47 cannot start an hour.
For example, masks 15, 14 and 7 share only bits 1 and 2, giving a result
of 2. Every snapshot returns all triangle masks in their original order.

## Two archive workloads

A seeded grid has 10 to 12 columns and 8 to 10 rows of gauges. Each
rectangular cell splits along one of its diagonals into two triangles.
This produces 126 to 198 spatially local queries. Each gauge belongs to
at most eight triangles. The same mesh serves both workloads.

- **Ordinary revisions** start with an incomplete day. Each gauge has a
  two-in-five chance of one gap lasting one to three reporting intervals.
  Later batches fill gaps at up to four gauges or reject an interval at
  up to five neighbors. Rejected reports stay rejected after an upload.
- **Adverse archive processing** reads successive days with independently
  generated gaps. Each day still has mostly complete records, yet many
  gauges can differ from the previous day. There is no overnight overlap.

These are quality flags for a spatial mesh. The original resource
calendar combines room, staff and equipment schedules. Here neighboring
triangles share corners, and an update can affect several adjacent
triangles. Neither case computes actual rainfall amounts.

## Specialist and limits

The specialist builds a list of incident triangles at each gauge and
evaluates the first snapshot. For each later snapshot it compares the
gauge masks, collects the changed gauges' lists and sums their lengths.
If that sum reaches the number of triangles it scans the whole mesh.
Otherwise it evaluates each listed triangle using the complete new
snapshot. A triangle with two changed corners can be evaluated twice.
Both writes agree, so no set union is needed. Equal snapshots share the
previous immutable result.

For G gauges and R triangles, setup takes O(G + R) work and stores 3R
incidence references. A transition with D incidences at changed gauges
costs O(G + min(D, R)) before copying R result references for a changed
snapshot. Index construction and comparisons can be wasted on successive
days, especially when a direct scan is cheap.

Run `python3 -B check.py /path/to/trial.py` with Python 3.10 or newer.
The checks compare complete answers and types, verify selected triangles
from the individual half hours, and include repeated rows, duplicate
corners, unused slots, empty inputs and day boundaries.
