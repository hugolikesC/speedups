# Building maintenance requests by service point

A facilities desk receives complete snapshots of a rolling journal for
64 service points. A point needs attention if its latest status in the
journal is open. Several calls about the same point can be resolved by
one visit. A point absent from the snapshot has unknown status.

## Byte format and answer

The byte 30 marks a record. The immediately following byte, when in the
range 128–191, opens a request for point 0–63 respectively. Values 192–255
clear the corresponding point. All other bytes have no effect. Each 30
can begin a header, even after another 30. Generated notes use printable
ASCII and a newline. The scanner needs no text decoding.

The answer is a tuple of two integer masks, the first byte or −1 for
empty input, and a Boolean indicating a trailing 30. Bit i of the first
mask means point i was mentioned. Bit i of the second means it is open.
For example, the byte sequence 30, 128, 30, 130, 30, 192 opens points 0
and 2, then clears point 0. Its answer is (5, 4, 30, False).

## Combining fragments

The only possible command across a cut consists of a trailing 30 and a
leading status byte. Apply that command to the left masks first. Then
replace the state of each point mentioned on the right with its right
state. Keep the outer boundary information. Empty fragments are neutral.
This covers exactly the commands of the concatenation in their original
order, so either grouping of three fragments gives the same result.

## Traffic and manual implementation

Each case starts with an empty local view and an initial sync of 640
records. Another 30 polls add 0–26 entries each. Five busy points receive
most requests. An older note can be amended, and an archive rotation
drops the first 200 entries when the journal exceeds 840. Only the
resulting full bytes reach the client.

The manual implementation keeps the previous bytes and answer. It
checks equality and then tests for an exact prefix. On an append it
reads new records, including a possible separator at the old end.
Otherwise it rebuilds from the complete snapshot. Prefix verification
can inspect the whole old snapshot. Splitting records takes temporary
space proportional to the region parsed. The masks describe the retained
journal only, so an archive can remove the last known status of a point.

Run `python3 -B check.py` with Python 3.10 or later. The checks use an
independent adjacent-byte scan, all status bytes, split headers, arbitrary
binary fragments, interleaved clients and previously returned answers.
