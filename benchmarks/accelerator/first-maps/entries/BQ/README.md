# Transit signs for a 24-cell display

A depot exports printable ASCII records such as
`04.30;01;Ash_Station;A1`. The sign needs `04:30 01 ASH STN A1`.
The formatter keeps both digits of the route, changes the clock separator,
turns field and word separators into spaces and uses uppercase lettering.
It shortens the destination words Station and Square to STN and SQ.

Each record has a 24-hour clock, a two-digit route, a two-word destination
and a two-character bay. The first word has at most six letters. The second
has at most five after abbreviation. Together with the four spaces, clock,
route and bay, the result fits in 24 cells without truncation or padding.
The format assumes these fields contain no other periods, semicolons or
underscores.

## Synthetic timetable

There are 64 routes with 128 departures each, spaced nine minutes apart
starting between 04:30 and 04:37. The seed shifts the route assignments,
bays, destinations and starting record. Walking consecutive positions
modulo 8,192 visits every slot and route pair once before wrapping. Different
routes have different numbers and different slots on one route have distinct
times. No extra record identifier is needed.

## First batch

The single-record function uses ordinary byte replacements. The batch
function joins records with a zero byte, builds one translation table to
combine uppercasing and separator changes, then applies the two abbreviations
and splits the result. Printable inputs cannot contain a zero byte. The
translation leaves it intact and neither abbreviation can cross it. The
split therefore returns one sign per input in the original order.

An entirely uniform batch needs only one conversion. For batches of at
least 64 entries the formatter also checks the first and last 32 rows.
If those 64 rows contain at most 32 distinct values, it processes each
distinct row once and restores positions by exact dictionary lookup.
The sample only decides whether to build that dictionary. It can miss a
repetitive middle or overestimate repetition when the ends look alike.

Joining and splitting allocate temporary storage proportional to the
processed bytes. On small batches the table and copies can cost more than
individual conversions. Dictionary construction also adds work when
few rows repeat. All preparation belongs to the current call.
