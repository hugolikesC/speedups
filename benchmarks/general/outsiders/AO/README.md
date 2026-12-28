# Horizontal coordinates for a reservation timeline

This application uses trial AO's `sensor` operation to lay out booking bars.
Each byte holds a five-minute slot measured from 08:00. Consecutive pairs
give the start and exclusive end of each booking in drawing order. The
renderer already knows which row each bar occupies.

Settings give the slot at the left edge of the view and the number of
pixels per slot. The output contains each endpoint's signed horizontal
coordinate, stored as two little-endian bytes. Offscreen endpoints stay
in the buffer for later clipping. For example, with slot 12 at the left
edge and five pixels per slot, a booking from slot 6 to slot 18 spans
coordinates −30 to 30.

## Traffic

* The ordinary job lays out five days for 36 rooms. Each day covers
  08:00 to 20:00. Bookings last 15 to 90 minutes, truncated at closing,
  with gaps of up to 45 minutes between them.
* The adverse job refreshes just twelve demonstration booths for one
  day. Each half-hour appointment from 09:00 to 17:00 has a three in
  four chance of being occupied. Only 25 endpoint values are possible.

AO's instrument example models a continuous sequence of readings.
Here the endpoints advance in pairs and jump back toward the start of
the day at each new row. The smaller refresh offers fewer endpoints
over which to spread table setup.

## Specialist and limits

`special` represents all possible coordinates as an arithmetic progression.
For fewer than 256 endpoints it selects just the requested coordinates
and packs them together. Otherwise it packs the whole axis in one call,
translates the low and high bytes separately and interleaves them. This
shares AO's column translation technique while using the known linear
mapping to avoid individual record encodings. Each call includes setup,
temporary buffers and final conversion to immutable bytes.

The mapping requires one integer scale and origin per batch. Origins
from 0 to 255 and scales from 1 to 128 keep all coordinates in signed
16-bit range. Work and storage, including the answer, are linear in the
number of endpoints plus the bounded axis. Full-axis setup can do
unnecessary work on a narrow grid.

Run `python3 -B check.py /path/to/trial.py` with Python 3.10 or later.
