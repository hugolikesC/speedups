# Consecutive late stops on a transit board

A dispatcher wants the longest stretch of stops expected to run at least
five minutes late on any one trip. The first such stretch wins a tie.
The board also reports total stops and late stops, so a single long
disruption can be distinguished from delays spread across many trips.

Each stop occupies one byte. Values 0 through 254 encode nonnegative
delay in ten-second units. Values 30 through 254 are late. Byte 255
separates trips and breaks a stretch without adding a stop. Every byte
string has a defined result, including empty data, consecutive separators
and fragments that begin or end inside a trip.

## Result and composition

The result is a tuple of seven integers in this order.

1. Byte length, including separators
2. Number of stops
3. Number of late stops
4. Length of the longest late stretch
5. Zero-based byte offset of its first occurrence, or −1 if none
6. Number of consecutive late stops at the beginning
7. Number of consecutive late stops at the end

For example, the bytes `8, 31, 37, 255, 32, 40` give
`(6, 5, 4, 2, 1, 0, 2)`. The two equal stretches belong to different trips.

`scan` marks late bytes and splits at all other bytes. `merge` adds the
first three counts. The longest stretch is either inside the left input,
across the join, or inside the right input. Checking these in order and
keeping only strict improvements preserves the earliest offset. Right
offsets shift by the left byte length. A leading or trailing stretch
extends through an entire fragment only when every byte in it is late.
These rules reproduce concatenation for any split, so merging is
associative on scan results. The empty scan is the identity.

## Snapshot traffic and manual implementation

Each seed supplies 20 complete boards, with four forecasts for each of
five service areas. A rolling departure list holds 192 to 256 trips of
30 to 56 stops each. New trips start with a varying delay that changes
along the route, with occasional hold-ups. On refresh, 35% to 55% of
the oldest trips leave the list, rounded down. Retained trips receive
forecast adjustments of up to a minute either way. New departures fill
the remaining slots. Switching areas replaces the entire board four
times. The client receives only the bytes.

`special().apply(data)` processes each board independently. It translates
the input to late markers and spaces. After measuring the leading stretch,
it searches for the first sequence one longer than the current record,
then extends that sequence to the next space or the end. Any skipped
stretch is too short to improve the answer. This avoids building a list
of all stretches but still allocates a full marker string and search
patterns. Both implementations read the complete snapshot. Merging two
summaries uses a fixed number of integer operations. No trip identifiers
or earlier boards are needed.

Run `python3 -B check.py` on Python 3.10 or later. The check uses a
byte-by-byte reference, both seeds, exhaustive short inputs around the
delay threshold, arbitrary binary data and unaligned fragments.
