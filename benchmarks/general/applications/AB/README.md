# Checking ink coverage during catalog revisions

A print shop receives a complete uncompressed CMYK preview whenever an
editor changes a catalog page. The shop tracks total coverage on each
printing plate. A sample of 0 leaves the paper clear and 255 means full
coverage. Dividing a channel sum by 255 gives the equivalent number of
fully covered pixels on that plate. The sums describe the preview and
do not account for press calibration, dot gain or physical ink use.

## Input and reply

Each snapshot starts at cyan and repeats cyan, magenta, yellow and black
in that order, one byte per sample. There are no headers or row padding.
A partial final pixel contributes exactly the samples present. Each reply
contains the byte length followed by the four integer sums in plate order.
An empty snapshot gives five zeros.

For example, the bytes 10, 20, 30, 40 and 50 produce (5, 60, 20, 30, 40).
If the split follows 20, the right fragment reports 30 in its first slot.
That slot belongs to yellow in the combined image.

## Methods

The scanner sums four strided slices. To merge fragments, rotate the
right fragment's four sums to the right by the left byte length modulo
four, then add corresponding totals and lengths. This works across
partial pixels. Rotations compose by adding the offsets modulo four,
so either grouping of three consecutive fragments gives the same result.

The manual implementation retains the previous proof in 2048-byte bands
and saves each band's contribution. All bands start at cyan, including
a short final band. On a same-length revision, compare each band exactly
at its old position. For a changed band, subtract its previous sums and
add its newly scanned sums. A length change rebuilds all bands. No edit
coordinates, next revision or page dimensions are needed.

Both approaches have linear worst-case work. Even an unchanged page
requires checking its bytes. Retention costs one page of bytes plus the
band records. A revision touching every band also pays for comparisons,
copying and bookkeeping.

## Synthetic proofs and checks

Each seed generates three successive designs at 128 by 96 pixels. Each
design has a colored header, nine swatches and three-digit prices. Six
price corrections and two swatch replacements follow each fresh design.
The two redesigns change many regions at once. The 27 snapshots contain
1,327,104 bytes in total.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare
both seeds and two interleaved instances against per-byte accounting.
They cover empty inputs, arbitrary binary fragments, both merge groupings,
changes across band boundaries, resizing and previously returned results.
