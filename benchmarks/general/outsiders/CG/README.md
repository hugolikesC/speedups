# Publishing bus timetables with CG

A timetable publisher receives departure patterns in order of departure
from the origin. Each byte names one of 256 patterns. The CG `print`
interface represents a corridor as a line, its displayed route number
as a program, and each downstream timing point as an optional station.

For each corridor the first output lists route numbers in departure order.
The next eight outputs list scheduled minutes from the origin to each
timing point, keeping only trips that call there. A byte of 255 in a
timing table means the trip skips that stop. Every list follows origin
order, even if an express bus could overtake another bus. The lists are
separate columns for publication, so their lengths can differ.

## Workloads

Four corridors each carry eight routes. A route has eight combinations
of peak or normal running times, local or limited stops, and full or
short trips. A short trip ends at the sixth or seventh timing point.
Segments take three to six minutes plus one minute in peak conditions.
Calling at a stop adds a minute of dwell before the next segment.

- **Ordinary** covers two weeks across all four corridors. A 16-hour
  service day uses quarter-hour slots. Headways vary by route and period.
  Trips in a shared slot follow route order.
- **Adverse** covers a weekend reissue for just one corridor. All four
  corridor outputs are still required, including empty columns. The
  catalog preparation cost is spread over fewer trips.

This distribution comes from repeating schedules and changes in service
frequency. Several trip patterns share a public route number. That number
alone cannot tell a publisher whether a trip stops or how long it takes.

## Specialist and checks

`special` builds the corridor code lists on each call and filters the
source once per corridor. It keeps the original trip codes while producing
the route list and translating each timing column. It removes 255 only
from translated stop lists. The method needs a temporary trip stream,
and each stop may require another pass to remove skipped entries. Many
corridors or a small reissue can make setup and repeated filtering costly.

Run `python3 -B check.py /path/to/trial.py` using the CG source and
Python 3.10 or later. The check expands trips individually and compares
ordered tuples and exact byte strings for seeds 1 and 2, empty groups,
duplicates, shared routes, and boundary values.
