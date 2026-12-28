# Bus departure seat shortfalls

A transit planner receives complete snapshots of the day's bus assignments.
The planner wants to know how many seats are missing on individual
departures. Extra seats on a different departure do not offset a shortage.

## Record and result

A departure occupies two unsigned bytes, scheduled seats followed by
assigned seats. Both fields accept 0 through 255. Zero assigned seats on a
scheduled departure means cancellation. Zero scheduled seats permits an
extra departure. An incomplete final record contributes no totals.

The result is a tuple of byte length, first byte, last byte, totals for
pairs starting at even offsets and totals for pairs starting at odd offsets.
The empty string has two `None` endpoints. Each totals tuple contains
scheduled seats, assigned seats, cancellations, departures running with a
smaller nonzero vehicle and the sum of positive seat deficits.

For example, three departures with seat pairs (40, 32), (24, 0) and
(48, 56) give even totals (112, 88, 1, 1, 32). The larger third vehicle
does not undo the first two deficits.

## Arbitrary fragments

The even totals describe the full timetable. The odd totals allow a
fragment to start halfway through a departure. To merge two nonempty
fragments, swap the right totals if the left length is odd. Add corresponding
totals and include the pair made from the last left and first right bytes.
That pair starts at the left length minus one. Every adjacent pair belongs
to one fragment or crosses the cut exactly once, so grouping merges in
either order gives the same result. Empty input is the identity.
Scanning is linear in the byte count. Merging uses constant space and work.

## Traffic and manual implementation

Each seed supplies 36 complete snapshots covering 80 routes with 48 to 88
departures each. Larger buses are scheduled in peak periods. Dispatchers
swap vehicles, cancel or restore trips and revise small groups of assignments.
Two full timetable refreshes replace the route plans and can change the
snapshot length. Only the current bytes reach the implementation.

Each `special()` instance keeps the previous snapshot in windows of 256
bytes with one extra byte on the right when available. A pair belongs to the
window containing its first byte. Even window widths preserve alignment.
On each `apply(data)`, compare complete windows including the extra byte.
Subtract counts for changed or removed windows and add counts for new
contents. The first call builds all counts. Every call still slices and
compares data and can require a full recount. Storage grows linearly with
the current snapshot. Insertions can shift all later windows.

Run `python3 -B check.py` here with Python 3.10 or later. The checks include
a separate adjacent-pair oracle, arbitrary binary splits, both merge orders,
changes at window boundaries, interleaved instances and retained answers.
