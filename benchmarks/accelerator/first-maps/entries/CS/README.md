# Local arrival times for a weekly timetable

A trip planner displays each leg's arrival weekday and 24-hour clock time at
the destination. The feed supplies both UTC offsets for that leg. They already
reflect any clock changes at the two endpoints. Elapsed minutes include any
connections. The display wraps weekly and omits the date.

Each integer packs four fields, from high to low.

| Bits | Meaning |
| --- | --- |
| 38 to 25 | Local departure minute from Monday midnight, 0 through 10079 |
| 24 to 14 | Elapsed minutes, 1 through 2047 |
| 13 to 7 | Origin UTC offset in quarter hours plus 48 |
| 6 to 0 | Destination UTC offset in quarter hours plus 48 |

The offset codes run from 0 through 104. For example, a Monday departure at
00:10 from UTC+05:45 with 90 minutes of travel to UTC arrives at Sun 19:55.
Subtracting the origin offset and adding the destination offset handles travel
in either direction across the date line.

## Shared formatting work

The single-leg calculation splits local arrival minutes into a day and a
time of day. For a sufficiently large and varied batch, the alternative builds
60 two-digit strings and 168 weekday and hour prefixes once inside the call.
The offset biases cancel. Dividing the adjusted minutes by 60 gives a whole
hour and a minute between 0 and 59, even before Monday. Taking the hour
modulo 168 selects the weekly prefix. Concatenating that prefix and the
minute gives the same label.

A uniform tuple needs one conversion. Short or apparently repetitive batches
skip the prefix table. A sample of nearby and spaced positions can enable a
cache keyed by the complete leg for this call alone. The sample can miss
duplicates or suggest caching when almost every leg is different. Unnecessary
cache entries and prefix construction can cost more than direct formatting.
Neither decision changes the labels or the order.

## Synthetic inputs

The departure minute advances by 100000007 modulo 10080. The step is coprime
to 10080, so no departure repeats in the first 8192 legs. The quotient selects
terminal offsets and extra travel time. The generated duration is at most
1516 minutes and all packed inputs fit in 39 bits. Neither conversion path
depends on this progression.
