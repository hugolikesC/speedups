# Counting rows on a shared departure board

Two routes serve the same stop. The board puts simultaneous departures
on one row. A planner comparing proposed timetables needs the number of
distinct departure minutes for each pair of service windows.

Each input contains two ASCII entries separated by one space. An entry
such as \`06:00-07:00/15\` schedules the first departure at 06:00 and one
every 15 minutes through 07:00 inclusive. The closing time is a limit.
A departure falls there only if the interval lands on it. Hours after
midnight continue past 23, so 24:00 and 00:00 are distinct. The parser
assumes two-digit fields, a positive interval and an ordered window.

For \`06:00-07:00/10 06:00-07:00/15\`, the routes have seven and five
departures. They coincide at 06:00, 06:30 and 07:00, giving nine rows.

## Combining schedules

The direct calculation inserts both ranges into a set. The batch version
represents each range as an integer with one bit per departure minute.
For a gap g and departure count c, the exact quotient
`(2**(g*c) - 1) // (2**g - 1)` is a geometric sum with bits at
0, g, 2g and so on through (c minus 1) times g. A left shift moves the
first bit to the starting minute. Bitwise OR merges the two routes and
the population count gives the row count.

Each distinct window gets one mask per call. Two different proposals can
share a window even if no complete pair repeats. A separate dictionary
shares whole answers and restores duplicates in request order. All setup
occurs during the call. Sparse schedules with few departures can make
set insertion cheaper than building masks. Unrelated pairs increase the
space used for both dictionaries.

## Proposal grid

The seed selects two service profiles. The first route varies its start
over 16 minutes and the second over eight. Each has eight possible
intervals, giving 128 and 64 distinct plans. Every sweep uses each first
plan once. For a given first plan, the second plan advances by one modulo
64 with each sweep. The 64 sweeps therefore cover 8,192 distinct ordered
pairs. The batch calculation has no dependency on this order or grid.
