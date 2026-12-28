# Campervan reservations over a rolling calendar

A rental desk reviews availability for three-day and seven-day trips. For
each duration it needs the number of possible starts and the first one in
display order. Windows overlap. Eight consecutive open days offer six starts
for a three-day trip and two for a seven-day trip.

## Exports

Each job contains five weekly snapshots of 256 synthetic vans. A row has a
four-digit fleet number, a vertical bar, 70 day codes and a newline. A full
stop marks an open day. B means booked, H means on hold and M means in the
workshop. Any byte except a full stop breaks an open run, so a trip cannot
cross a row boundary. This rule also covers arbitrary binary fragments.

Every weekly review moves the start of the calendar forward seven days.
Holds convert to bookings or expire. New requests succeed only when the
entire requested interval is open. The desk can answer a booking enquiry
from the first export. Later exports shift every row even when many bookings
stay in place.

## Answer and example

The tuple contains the byte length, leading and trailing open runs capped at
six days each, total open days, then one pair for three days and one for
seven. Each pair gives the start count and first zero-based byte offset,
with −1 for no match. In a complete export, divide the offset by 76 to get
the row number and subtract five from the remainder to get the day index.
Catalog order takes priority over date.

For the abbreviated row `1000|........` followed by a newline, the answer is
`(14, 0, 0, 8, (6, 5), (2, 5))`.

## Computation and limits

The scanner translates bytes to open or blocked flags. Bit 8i of a
little-endian integer represents position i. Intersecting shifted copies
marks every eligible start, including overlapping ones. Counting set bits
gives the totals. A byte search finds the first start. The manual client
also keeps the preceding flag string and answer. A change from a hold to a
booking alone leaves the flags unchanged. Translation and exact comparison
still cost linear work, and the scanner uses linear temporary space.

Merging counts every window inside either part and adds the windows crossing
the cut. A crossing window uses at least one day on each side, so six days
of boundary information suffice. Its earliest possible start uses the most
available days on the left. This partitions all starts exactly at every
cut, making the merge associative. The model omits rates and minimum stays
that vary by date.

Run `python3 -B check.py` here with Python 3.10 or later. The checks use an
independent run counter, both seeds, arbitrary binary inputs, empty strings,
unaligned splits, different merge orders and retained replies.
