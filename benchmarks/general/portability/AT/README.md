# Jump to a photo by corrected capture time

An editor has a cue sheet in whole seconds and a catalog in import order.
For each cue, select the first row captured during that second after
clock correction. The first imported frame wins even if another camera
captured an earlier instant in the same second. A missing cue returns −1.

Each row holds eight plain signed 31-bit integers in this order.

1. Camera number
2. Camera day relative to a common reference midnight
3. Milliseconds since the camera's midnight, from 0 through 86,399,999
4. Signed correction in milliseconds to add to the camera clock
5. ISO setting
6. Aperture in tenths of an f-number
7. Exposure duration in microseconds
8. Focal length in millimeters

Days contain 86,400 seconds. The correction on each row is authoritative.
The lookup does not estimate clock drift or perform time zone conversion.
A cue t includes corrected times from 1000t milliseconds inclusive through
1000(t+1) exclusive. Floor division handles negative times and corrections
that cross midnight. For example, day 0 at millisecond 500 with a correction
of −501 belongs to second −1. A lookup for −1 returns a nonnegative row
index when that second exists.

## Synthetic inputs

`cases(seed)` returns two pairs of immutable row and cue tuples. The
ordinary job follows 24–28 bursts of 24–42 frames. Shutter settings
are shared within a take and the camera clock is recalibrated every
seven takes. The trigger log supplies starting cues, follow-up cues,
a pre-roll mark and revisits.

The adverse job imports two overlapping interval-camera cards in reverse
session order. Each has 270–350 frames, with settings and clock correction
assigned in blocks of 80. A reviewer steps through consecutive seconds
of the earlier session. Captures are two to five seconds apart, leaving
gaps. The review also visits the handover and repeats the first cue.

## Lookup and checks

`project(row)` computes the corrected second. `special(rows, requests)`
builds a fresh dictionary of first indices in a single pass, then returns
a tuple in cue order including duplicates. With N rows, Q cues and U
distinct seconds, expected work is O(N + Q) with O(U) index storage and
O(Q) output space. Construction reads every row even for early matches.

Run `python3 -B check.py` with Python 3.10 or later. It compares the
answers with independent millisecond interval scans and checks order,
repeated keys, exact types and midnight boundaries.
