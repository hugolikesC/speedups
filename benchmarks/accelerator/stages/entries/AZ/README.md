# Weekly calendar labels for work tickets

A dispatch board groups work by ISO week. Each ticket needs a label with the weekday, calendar date and local time window. Several tickets can share a booking. The printer handles their ticket numbers separately.

## Ticket format

The incoming integer has 15 decimal digits in the layout `YYYYMMDDSSQNNNN`.

- `YYYYMMDD` is a valid Gregorian date with a four-digit year.
- `SS` is the start slot from 00 to 95, counting quarter hours from midnight.
- `Q` is the duration in quarter hours from 1 to 9.
- `NNNN` is the ticket number for this export.

The calendar uses local clock slots without time zone conversions. If a booking ends at or beyond midnight, its label marks the following day. The ISO week belongs to the start date and can have a different year from that date.

For ticket `202402299540017`, the printer first receives the fixed-width ASCII booking code `b"20240229954"`. Slot 95 starts at 23:45 and four quarters add an hour. The final label is `2024-W09 Thu 2024-02-29 23:45-00:45 (+1 day)`.

## First-batch implementation

The direct calculation formats the booking code as bytes, then parses it to make the label. The batch calculation can use the integer quotient after removing the four ticket digits. The fixed-width decimal encoding makes this quotient an exact key for the bytes.

Three local dictionaries store complete labels, date headings and time windows. On a new booking, the date determines the ISO week and weekday independently of the start and duration. Conversely, the start and duration determine the clock text and midnight marker independently of the date. Even distinct bookings can therefore share either part. Each ticket still produces a label in input order.

Storage in addition to the output grows with the distinct bookings, dates and windows in that call. There are at most 864 time windows. Lookups and allocations can cost more than fresh formatting for short lists or when both components change on every ticket.

## Synthetic input

The seed selects an initial quarter hour and a ticket number offset. Each distinct booking starts one slot later than the previous one, including across dates. Position `i` uses booking `i % k` and its own successive ticket number. The largest offset is 1073, so even the last of 8192 numbers fits in four digits. The tickets can refer to independent work locations. Overlapping windows are allowed.
