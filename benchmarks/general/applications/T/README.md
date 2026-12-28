# First open maintenance orders by trade

A dispatcher opens a five-day schedule and needs a shortcut to the first
available work order for each trade. Each shortcut gives the order number
for display and the byte offset for jumping to the entry in the export.
The order of the file defines priority.

## Input

Six successive snapshots cover a rolling five-day window in an office
complex. Each day has 110 to 140 work orders sorted by building, floor
and order number. A refresh drops the earliest day and adds a new one.
Some retained orders move from open to assigned or from held to open.
Each refresh supplies the complete export without edit positions.

Records start with the ASCII record separator, byte 30. For example,
`b"\x1eO|PT|000421|D02|B07|L03|paint alcove\n"` is an open painting job.
Status O means open, A assigned and H held. The four trade codes in
output order are PT for painting, FL for flooring, BL for blinds and
CB for cabinetry.

## Exact result

The summary contains the byte length, the first and last eleven bytes
or as many as exist, and a tuple of four shortcuts. Each shortcut is
a pair of the zero-based offset of the record separator and the six
identifier bytes. A missing trade returns `None` in its slot.

For arbitrary binary input a match requires the exact six-byte open
marker for that trade followed by any six bytes. The identifier is
opaque and may contain another marker. An incomplete header at the end
does not qualify. The body need not be complete. The export format
reserves byte 30 for headers, and raw input receives no extra validation.

## Combining pieces

A header occupies twelve bytes. Any match crossing a join fits inside
the last eleven bytes on the left plus the first eleven on the right.
Neither fragment alone can hold a complete header. For each trade take
the first available match from the left, the join or the right, in that
order, translating offsets into the combined buffer. Rebuilding the outer
fragments gives the exact summary of the concatenation, so grouping
joins differently preserves the answer.

The manual implementation searches the supplied bytes directly once per
trade, stopping each search at its first eligible marker. It retains no
previous snapshot. A missing trade can require a whole-buffer search.
The summary and the work per join are bounded independently of file size.

Run `python3 -B check.py` on Python 3.10 or later. Checks compare against
a bytewise reader and exercise arbitrary splits, reassociation, binary
identifiers, overlapping headers, empty inputs and retained replies.
