# Photo catalog import

For every photo, assign a UTC day and sort time, record the time source,
and specify a preview that fits a 512 by 512 box. Preserve import order.
Each job is a pair of tuples containing 128 to 768 metadata rows and an
empty request tuple.

## Metadata

Each row contains seven integers in this order.

| Field | Meaning |
|---|---|
| Width, height | Two stored pixel dimensions, each from 1 to 65535 |
| Orientation | EXIF orientation from 1 to 8, or 0 for absent |
| Capture time | Local wall seconds from 2020-01-01 midnight, or -1 for missing |
| Embedded offset | Minutes east of UTC supplied by the file |
| Device offset | Minutes east of UTC from the device import settings |
| Modification time | File timestamp in UTC seconds from 2020-01-01 midnight UTC |

Timestamps when present range from 0 to 800000000. Offsets range from
-840 to 840 minutes, with 1440 indicating unknown. These are fixed offsets
for the photo. The importer does no time zone lookup, daylight saving
inference, leap second handling or clock repair.

## Catalog entry

The answer for a row is a tuple of six integers giving UTC day relative
to the epoch, second within the day, time source, orientation, preview
width and preview height. Subtract the embedded offset from the local
clock when available (source 0), otherwise use the device offset (source 1).
If the clock or both offsets are missing, use the file timestamp (source 2).
A day has 86400 seconds. A local timestamp near the epoch can yield a
negative UTC day.

Missing orientation becomes 1. Codes 5 through 8 exchange the axes.
Preserve the code for the renderer, including any reflection. Keep small
images at their original size. For larger images, scale the long edge to
512 and round the proportional short edge to the nearest integer, with
halves rounded up and a minimum of one pixel. For example, input
`(3, 1024, 6, 0, 60, 0, 123)` yields `(-1, 82800, 0, 6, 512, 2)`.

## Workloads and checks

The ordinary stream consists of four device batches of 64 to 128 photos.
They cover embedded offsets, device defaults, exports without capture
times and files with unzoned local clocks. The equally long adverse
stream mixes arbitrary crops, small copies, orientation codes, missing
fields and offset combinations from one row to the next.

`compute` reads individual fields as needed. The hand-written batch
baseline `special` unpacks each native tuple, scales before applying
orientation and appends the completed entry in one pass. Exchanging
axes preserves the scale factor. Both methods use constant work per
row with no persistent state. Only metadata is processed.

Run `python3 -B check.py` here with Python 3.10 or later. The checks use
a separate rational scaling reference, both generated seeds, and boundary
cases for offsets, missing clocks, rounding and all orientations.
