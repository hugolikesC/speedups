# Broadcast placements in calendar order

Several clips can share a scheduled break on one channel. Each placement
has a separate reference. The channel display needs a readable label for
every placement and must be able to sort those labels into calendar order.

A placement record such as `P0000000000001 28022024/2505/03` starts with
a P, thirteen digits and one space. The first stage extracts the ASCII
slot code `28022024/2505/03` as bytes for the display system. Its fields
are the broadcast date in day-month-year order, the broadcast clock and
a two-digit channel number.

The schedule runs from 06:00 through 29:59. Hours 24 through 29 refer to
the next calendar morning. In this example the clock reads 25:05 on the
broadcast day of 28 February 2024. The display receives a label with
two spaces before the channel caption.

    2024-02-29 Thu 01:05  Channel 03

The second stage advances the date when needed and uses the weekday of
the resulting date. The year comes first, the weekday is constant within
a date, and clock and channel fields have fixed widths. Sorting the bytes
therefore sorts by calendar date, time and channel. The batch function
itself retains input order and every duplicate. The format assumes valid
local schedule times in one calendar, with no time zone conversion.

## Sharing work within a batch

The handwritten version keeps the ASCII slot text as a dictionary key.
Encoding is one-to-one on this alphabet. A hit can return the complete
label without repeating the calendar calculation. A new slot can still
share two pieces with earlier labels.

- The broadcast date and hour determine the calendar date, weekday and
  displayed hour. A change of minute cannot cross the midnight boundary.
- The remaining minute and channel determine the rest of the label.
  Replacing their slash with the channel caption gives the same bytes as
  formatting those fields separately.

All three dictionaries start empty on every call. They grow with the
numbers of distinct slots, date-hour pairs and minute-channel pairs.
Small batches or schedules spanning many unrelated hours may save too
little work to cover slicing, hashing and storing the labels.

## Synthetic schedules

Each seed has a separate block of 8192 placement numbers. Even the largest
reference number fits in thirteen digits. One generated week contains
10,752 possible slots across seven days, 96 quarter hours and 16 channels.
The generator advances by 173 positions modulo 10,752. The two numbers
are coprime, so the first 8192 positions are distinct. Cycling through
the first k slots makes the code depend only on the seed and the row
index modulo k.

Within one such week, even distinct slots use at most 168 date-hour
pairs and 64 minute-channel pairs. The implementation also accepts other
minutes, two-digit channels and batches spanning multiple weeks.
