# Weekly reservation capacity of park courts

A parks department imports one schedule per court. It needs the number of
complete reservations the court can offer in a regular week. The booking
length includes any changeover time. The calculation assumes a fresh start
at the beginning of each opening window and no bookings during the break.

`C000018 MTWTF-- 45 08:00-11:30 13:15-18:45`

This court opens Monday through Friday. The morning has 210 minutes, enough
for four 45-minute bookings. The afternoon has 330 minutes, enough for seven.
The weekly capacity is 55. Pooling the 30 unused morning minutes with the
15 unused afternoon minutes would invent an extra reservation each day.

## Input and bounds

Fields use single spaces. The seven mask positions run from Monday through
Sunday, with a dash for each closed day. Each open day follows the same two
nonoverlapping windows. Times are zero-padded 24-hour clock readings within
one day. The output is an integer count of slots before any bookings.

The generator assigns a block of 8192 distinct serial numbers to each seed.
Even the largest serial fits in 13 digits, so each row fits in 49 printable
ASCII characters. A fixed stride through the schedule combinations varies
the days, booking length and four quarter-hour endpoints. Morning windows
span at most six hours and afternoon windows at most eight. With bookings
of at least 30 minutes the weekly count cannot exceed 196.

## First batch

The direct conversion parses each clock reading and divides each duration
separately by the booking length. The batch version first handles empty and
uniform inputs. Otherwise it evaluates each distinct row once. It shares
window durations across different courts, even if their booking lengths
or opening days differ. Fixed digit positions allow the hours and minutes
to be subtracted directly. For example, a difference of one in the tens
of hours contributes 600 minutes. The digit character offsets cancel.

There are at most 13 times 7 morning windows and 5 times 19 afternoon
windows in the generated schedules. A batch of 8192 distinct records can
therefore require at most 186 window calculations, even when there are no
duplicate records to remove. Every distinct row still needs splitting,
two lookups and its own capacity calculation.

Dictionary insertion order gives the output order when all rows are
distinct. Otherwise the original rows retrieve the answers at every
position. Both dictionaries are local to the call. With ordinary hashing,
work is linear in the number of records and temporary storage scales with
distinct records and windows. Small batches with little sharing can spend
more on the dictionaries than they save. The digit arithmetic assumes the
given fixed clock format and does not validate free-form text.
