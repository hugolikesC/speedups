# Assigning extra staff to museum galleries

At each planning meeting, staff need the three jobs that require the most
extra quarter hours. A job covers one kind of work in one gallery. Each
reply lists the job name and number of extra blocks. Omit jobs already
covered, even if that leaves the list empty.

Each frame contains four complete byte catalogues and twelve nonnegative
staff bookings in minutes. Gallery order is Prints, Ceramics, Textiles,
Metalwork. Within each gallery the bookings cover catalogue, labels, then
display. This order also breaks ties, with earlier jobs first.

An exhibit card might read

    2063 C-D | glazed tile | cobalt blue chevrons | bay 08, position 08

Only the three flag positions may use uppercase ASCII. A dash means
that task is clear. C requests a catalogue correction taking eight minutes.
L requests a new label. Each sheet of up to six labels takes twenty minutes.
D requests display fitting at twelve minutes per object, plus ten minutes
once per gallery with any fittings. The example card needs a correction
and a fitting. Subtract the booking for each job before rounding any
positive remainder up to a whole quarter hour.

## How the two stages interact

Each gallery has its own document pipeline. Counting the three reserved
bytes gives an additive summary even when a cut splits a card. The counts
are added before converting to minutes so a split cannot create an extra
sheet or setup charge. Unchanged text can be reused, and a description
edit alone leaves the counts unchanged. A free text export allowing these
uppercase letters elsewhere would need a different scanner.

The watch receives a pair of required and booked minutes per job. It reads
the pair for each ticket, subtracts, converts the gap to blocks and ranks
the positions. A change from six labels to five still needs one sheet, so
the label field can stay equal. A new booking alone can change the leaders.
Only the winning positions need conversion back to named jobs.

The local stream updates one gallery between meetings and rotates an hour
of display help among galleries. The turnover stream considers different
exhibits and schedules at every meeting. The ordinary solution runs three
built-in byte counts per catalogue and stably sorts twelve scores. Initial
scans, finding common text, submitting all twelve fields and maintaining
the ranking can cost more than this small calculation, especially when
whole catalogues change.
