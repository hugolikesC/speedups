# Photo album frame previews

A page editor previews the first catalog photo that matches both the
selected capture day and the shape of the frame. Each change produces
one zero-based row index in request order. Repeating a choice repeats
its answer. A missing match returns −1. Catalog order breaks ties.

## Metadata and keys

A photo row contains five integers in order.

1. Capture time in UTC minutes from a fixed midnight epoch
2. Local offset in minutes at capture, added to UTC
3. Cropped width in pixels before rotation
4. Cropped height in pixels before rotation
5. Clockwise quarter turns from 0 through 3

Dimensions are positive. The local day is the floor of the sum of the
first two fields divided by 1,440. Odd rotations exchange width and
height. The displayed shape code is 0 for landscape, 1 for portrait
and 2 for square. Both the editor and `project` encode a choice as
three times the day plus the shape code.

For example, a photo captured at UTC minute 1,380 with an offset of
60 minutes belongs to local day 1. Rotating an 800 by 600 crop by one
quarter turn makes it portrait, giving key 4. No image data is needed.
The model uses the stored offset and ignores calendar names, daylight
saving rules, thumbnail decoding and rendering.

## Input patterns

`cases(seed)` generates one immutable catalog for both jobs. There are
36 weekly imports in newest-first order, each containing 16 to 36
photos taken on a single local day. Times, offsets, crops, rotations
and import days vary using a local random generator.

The ordinary job opens on the day after the latest shoot, compares all
three frames on that shoot, then visits 17 earlier shoots. The editor
sometimes changes the frame and sometimes undoes that change. The
adverse job tries all three frames on the oldest shoot, then advances
a day at a time with a square frame. Many dates are empty, and the
relevant imports are near the end of the catalog. Each job has the
same number of requests, between 21 and 55.

## Baseline and checks

`special` sees the supplied batch. It groups requested shapes by day,
scans in catalog order and records each first match once. It removes
resolved choices and stops if none remain. The final lookup restores
request order and duplicates. Setup is local to the call. With N rows
and Q requests, expected work is O(N + Q) with ordinary integer hashes.
Extra storage is proportional to the number of distinct requests plus
the Q answers. This baseline assumes a fixed catalog during a batch.
It models the sequence of preview choices, excluding user interaction
and the cost of keeping an index across edits.

Run `python3 -B check.py` from this directory. The checks cover both
seeds, local midnight boundaries, negative days, all rotations, repeated
keys, reversed catalogs and absent choices.
