# Planning photo catalog tiles

A contact sheet reserves a rectangle for each photo before fetching pixels.
The planner reads catalog metadata and selects a preview, an original or a
placeholder. It reports the intended geometry even when a drive is offline.

## Input

`cases(seed)` returns `ordinary` and `adverse` in that order. Each contains
a tuple of rows and an empty request tuple. Each row has 15 integer fields
in the following order.

| Indices | Meaning |
| --- | --- |
| 0, 1 | Stored pixel width and height, both positive |
| 2 | EXIF orientation from 1 to 8 |
| 3 | Additional clockwise quarter turns from 0 to 3 |
| 4 through 7 | Crop left, top, right and bottom in stored pixels |
| 8 | Color adjustment flag |
| 9, 10 | Stored width and height of the embedded preview copied at import |
| 11 | Original file online flag |
| 12, 13 | Positive tile box width and height |
| 14 | Day of catalog activity, used to describe the stream |

Flags are zero or one. A crop is a nonempty in-bounds rectangle with
exclusive right and bottom edges. Four zeros mean no crop. A missing
preview has two zero dimensions. Otherwise both dimensions are positive
and no larger than the stored original. The preview depicts the whole
image before edits in the same stored orientation.

## Output

`compute(row)` returns oriented content width and height, target width and
height, then a source code. EXIF orientations 5 through 8 swap the axes.
An odd number of extra turns swaps them again. Mirroring leaves dimensions
unchanged. Fit the content inside the box without enlarging the original,
rounding each scaled length down with a minimum of one pixel.

Crops and color adjustments require the original. An unedited preview can
follow the same orientation changes. Source 1 uses it if it covers both
target dimensions. Otherwise source 2 requests the online original. With
the original offline, source 3 uses an undersized unedited preview and
source 0 reserves a placeholder if no usable preview exists.

```python
from workload import compute

row = (4032, 3024, 6, 0, 0, 0, 0, 0, 0, 512, 384, 1, 224, 168, 1)
assert compute(row) == (3024, 4032, 126, 168, 1)
```

## Activity and checks

Nine days each contain 22 to 40 routine records. A group of up to eight
shares a device, viewing box and drive availability. The adverse stream
keeps this traffic and adds 135 to 166 scans and panoramas on day six and
154 to 189 print selections with frequent crops on day eight. The records
are synthetic. They model metadata decisions only. Pixel decoding, drive
access and image quality are outside the calculation.

`special(rows, requests)` processes the stream in one loop, swaps the box
axes when needed and compares preview sizes in stored coordinates. It
returns every answer in order and uses constant working space beyond the
output list and tuple. Both approaches take linear work in the row count.

Run `python3 -B check.py` on Python 3.10 or newer. The checks use a separate
rational scaling calculation, exercise all orientations and source choices,
and verify both streams for seeds 1 and 2.
