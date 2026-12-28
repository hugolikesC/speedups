# Source sample counts for sound edits

An editor needs to know how many sample frames to read for each lane of
a cut. The input is a printable ASCII metadata row. No audio is needed.

```text
000059999,000100001,044100,R1-C2-BOOM
```

The first two fields are elapsed times written as `HHMMSSmmm`, with
two digits each for hours, minutes and seconds and three for milliseconds.
The third field is a six-digit positive sample rate in hertz. The final
field identifies a lane. The cut includes the start and excludes the end,
which must be later on the same timeline. With less than 100 hours
and a rate below one million hertz, even the longest interval needs
fewer than 360 billion frames.

The result counts all sample frames that overlap the cut. Round the
start down to a sample boundary and the end up. In the example, the cut
extends one millisecond either side of the minute mark. At 44,100 Hz each
side covers 44.1 sample periods, so 45 frames on each side are needed.
Rounding just the two-millisecond duration would give 89 instead of 90.

## What the batch shares

The generator gives each cut a number and each recording lane a distinct
microphone label. Even one lane per cut gives 8,192 distinct rows before
the four-digit cut number runs out. Linked lanes share their edit points
and sample rate.

The batch function groups identical rows. A single distinct row needs one
conversion. For a mix of rows it computes one count per distinct 26-byte
prefix, which contains both times and the full rate. Both dictionaries are
built inside the call. Insertion order suffices for distinct rows. A final
lookup restores repeats in the requested order.

The single-row conversion parses hours, minutes and the milliseconds
within a minute. The batch version reads each nine-digit field as one
integer. That treats a minute as 100 seconds. For a timestamp with h
hours and m minutes, the excess in milliseconds is

```text
40,000 * (100 * h + m) + 2,400,000 * h
```

Subtracting the difference in excess from the end leaves both timestamps
shifted by the same whole number of seconds. At an integer sample rate
that shift moves both rounded boundaries by exactly the same number of
frames. This also works across hour boundaries.

With ordinary hashing, work is linear in the row count and the tables
grow with distinct rows and intervals. For tiny batches or unrelated
cuts, grouping and slicing can cost more than they save. The fixed
widths are part of the format.

Run `python3 -B -bb check.py` for hand calculations, an independent
whole-second and fractional calculation, mixed reels, repeated and
reordered rows, and both 8,192-record sets.
