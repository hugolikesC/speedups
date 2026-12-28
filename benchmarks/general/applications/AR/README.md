# Weekly rental openings across a campervan fleet

A reservation desk polls a calendar to count possible seven-day stays.
It also needs the first available start in display order, prioritizing
vehicle order and then date. Eight consecutive open days offer two
starts for the same vehicle. These alternatives overlap, so the count
does not represent simultaneous bookings.

Each synthetic poll supplies the full calendar. A vehicle occupies one
row of 84 days. A period marks an available day, H a provisional hold
and B a confirmed booking. One LF separates adjacent rows. Every byte
except a period interrupts availability, including unknown binary data.
A stay cannot cross from one vehicle to another.

The generator creates 48 polls for 100 to 139 vehicles. Each poll after
the first has a one in six chance of changing a stay. A hold can be
placed, confirmed or released, and a booking can be cancelled. The
calendar horizon and vehicle order stay fixed during the polling period.

## Result and computation

The ordered reply contains the byte length, leading and trailing free
run lengths capped at six, the number of seven-day starts and the first
start's zero-based byte offset. A missing start has offset -1. For a
generated calendar, dividing a valid offset by 85 gives the vehicle
index as quotient and day index as remainder.

The scanner finds the first opening by literal search. If one exists,
it marks a free day with the low bit of its byte in a little-endian
integer. Intersections with shifted copies identify consecutive pairs,
then groups of four. Two four-day groups three days apart cover seven
days. Counting the remaining bits counts all starts.

To merge adjacent chunks, let L and R be the capped free runs touching
the cut. A crossing stay uses between one and six days on either side.
Exactly max(0, L + R - 6) starts cross the cut. Their first possible
offset is the left length minus L. Starts wholly on the left precede
these, and starts wholly on the right follow them. Extend the prefix
only if the entire left chunk is free, then cap it at six. Apply the
same rule from the right for the suffix.
This reconstructs the same summary for any grouping of chunks.

The manual poller retains one snapshot and its immutable reply. Equal
bytes reuse the reply. Comparing equal snapshots may read every byte.
A changed poll takes a full scan and temporary space proportional to
its length, even when a hold becomes a booking without freeing any days.

Run `python3 -B check.py` on Python 3.10 or later. The checks use a
separate window-by-window count, arbitrary split points, empty and
binary inputs, interleaved pollers and saved answers.
