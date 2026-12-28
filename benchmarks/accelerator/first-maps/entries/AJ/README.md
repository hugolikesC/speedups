# Next departure on a weekly transit board

A board needs the wait in whole minutes for each route at a particular
refresh time. An exact departure returns zero. The board uses a repeating
seven-day schedule, fixed 24-hour days and minute precision. Holidays,
clock changes and live delays are outside this example.

In `7 06:00-25:00/20 1@00:53` the service runs on Sunday, every 20 minutes
from 06:00 through 01:00 the following morning. At 00:53 on Monday the
wait is seven minutes. Digits 1 through 7 mean Monday through Sunday.
Several digits list all operating days. The end is an inclusive cutoff.
For example, a service starting at 06:00 with a 20-minute interval and
a cutoff of 24:55 makes its last departure at 24:40.

## Batch calculation

`convert` considers each operating day separately. It computes minutes
since that day's most recent opening modulo one week. It rounds up to the
next departure on that run, or uses the next week's opening if the cutoff
has passed. The smallest wait wins.

`fast` groups equal records and uses the direct calculation for up to
four distinct records. For larger sets it parses each distinct timetable
and board timestamp once. Each calendar gets a seven-entry table giving
weekday activity and the distance from that day's nominal opening to
the next strictly later active opening.

A service starts within its named day and runs for less than 24 hours.
Before today's opening the only possible ongoing service belongs to
yesterday. Otherwise it belongs to today. With that adjustment, elapsed
time since the nominal opening lies between 0 and 1,439 minutes. If the
day is active and the last aligned departure has not passed, the wait is
the distance to the next interval boundary. In every other case the
table gives the next opening, from which the elapsed minutes are subtracted.
Sunday departures crossing into Monday follow the same rule.

The function uses dictionary insertion order when every input is distinct.
For repeated records it looks up every answer in the original order.
All tables are built inside the call. A batch with little overlap in
timetables or timestamps may spend more on parsing tables and dictionary
entries than it saves. The shortcut assumes fixed-width clocks, a common
opening time across the listed days and no overlapping daily windows.

## Inputs and checks

Each synthetic grid pairs 128 plans with 64 refresh times spread through
a week. Eight calendars have 16 disjoint ten-minute bands for their
opening times. The refresh times are distinct offsets shifted together
modulo one week. An odd stride modulo 8,192 permutes all pairs, so every
prefix is distinct. The seed varies the plans, times and traversal.
No identifiers are added solely to distinguish records.

The checks enumerate all actual departures for each plan and find the
next one by binary search. They cover two full grids, short inputs,
hand-worked overnight and weekend boundaries, reordered batches and
repeated records from different grids.
