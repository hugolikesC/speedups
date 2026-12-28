# Workshop dispatch cards

A community workshop posts a card for each of the k most requested
materials. Each card gives the bin and the earliest start time on the
assigned tool. An empty bin calls for restocking. A fully booked tool
leaves the material on hold. Cards show independent options against one
snapshot. They never reserve slots, so two cards can offer the same time.

## Inputs and replies

A payload pairs setup data with complete ledger revisions. Setup contains
the ordered catalog, initial field pairs and k. Each catalog row gives a
unique ASCII material code, a tool name and a positive duration in
half-hour blocks. Material codes are identifiers with letters, digits
and underscores and cannot start with a digit. Tool names contain a space,
so the two sets of field names are disjoint.

Each revision pairs a byte ledger with absolute field replacements. A
ticket line contains a decimal ID, a tab, one catalog code and a newline.
At least k distinct codes occur. A material field holds its bin or
`None`. Each tool field holds 16 bytes starting at 09:00, with `.` for
an open block and `X` for a booking. Replacements apply before dispatch.
The reply for each revision is a tuple of material and instruction pairs
in descending ticket count, breaking ties by catalog order.

## Two implementations

The direct path splits each full ledger, counts the material column with
`Counter` and stably sorts catalog entries. The integrated path builds
`words(vocabulary, k)` once. Its tokenizer ignores the numeric IDs.
The resulting distinct catalog rows become the request batch for
`watch`. That program reads each bin and consults a tool calendar only
when stock is present. The `then` stage searches for consecutive open
blocks and formats the card. Materials with matching bins, tools,
durations and bookings can share this step.

The local stream corrects neighboring tickets and changes one bin or
booking at a time. Some revisions keep the ledger unchanged. The turnover
stream replaces the ledger and all calendars and revises several bins.
Both streams contain 16 snapshots of 208 tickets. Whole-document
comparison, cache maintenance and formatting short cards can outweigh
the saved work, especially across shifts. The vocabulary stays fixed.

Run `python3 -B -S check.py` with the package root on `PYTHONPATH`.
The checks include a hand-worked booking change while a bin is empty,
a tie at the cutoff and an opening in the last two slots. They compare
complete replies in four accelerator configurations on both streams.
