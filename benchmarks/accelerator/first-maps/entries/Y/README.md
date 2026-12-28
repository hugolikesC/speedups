# Rail timetable board times

A synthetic line has 32 stations numbered from 0 to 31. A board request identifies a train and a station. The board shows departure at the origin and arrival at every other station. It returns seconds since midnight on the service day, so a train arriving after midnight keeps its place after the evening services.

The low five bits of the request give the station. Bit 5 selects the return direction from station 31. The remaining bits give the departure number from 0 through 145 in that direction. There are 9,344 possible requests. The generator walks them with a stride coprime to 9,344, so the first 8,192 entries are always distinct.

## Timetable

Outward departures start at 05:00 and use six successive intervals with different frequencies. The return timetable runs three minutes later. Both directions use the same running time for a given segment. Trains stop for 25 seconds at each intermediate station. For example, the first train reaches station 2 at 05:03:40 after 110 seconds of travel, a stop and another 85 seconds of travel.

## First batch

The scalar calculation locates the departure in the timetable and sums the relevant segments. The batch calculation separates the train's departure from its offset at the requested platform. Every call that takes this path builds 146 departure times and 64 offsets. Two running totals visit the route in opposite directions. Subtracting one dwell before the first step ensures that travelling over three segments charges two stops. Two lookups and one addition then give each requested time in input order.

A constant batch needs one conversion. For fewer than 12 requests the implementation otherwise uses the scalar calculation to avoid building both tables. This cutoff is a heuristic. A batch with only a few distinct requests can still pay for many unused entries. If a timetable adds express trains or varies running times by hour, one common set of offsets would no longer suffice.
