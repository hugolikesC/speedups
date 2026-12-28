# Weekly meeting room credits

A workplace shares a weekly allowance of 40 room-hours across three
meeting rooms. Billing records the number of occupied rooms in each
quarter-hour. Two simultaneous bookings use two credits in that interval.
The requested answer is the remaining allowance for each reporting
interval, in input order. Use beyond the allowance is billed separately.

## Events and histories

The state is an integer from 0 to 160 in quarter-hour credits. Events
0 through 3 deduct that many credits, stopping at zero. Event 4 starts
a new billing week with 160 credits. Unused credits expire. The reset
is explicit, so a history can begin anywhere in a week.

For example, start with five credits and process 3, 3, 4, 2, 0, 1.
The first two intervals exhaust the allowance. The new week then uses
three credits, leaving 157.

The sample contains 28 independent sites, four for each calendar span
from one through seven weeks. Each week has 672 intervals. Rooms take
bookings on weekdays between 8 am and 6 pm. Sites vary in demand and
sessions last one to eight intervals, clipped at closing. Each stream
is cropped within its first and last weeks. The initial balance reflects
earlier bookings in the first week. The table is fixed across seeds.

## Manual calculation

Find the last weekly reset in the supplied bytes. Use the opening balance
if there is no reset, otherwise use the reset row of the transition table.
Count each positive occupancy code after that point and subtract the
weighted total, clamping once at zero. This is exact because every
remaining event either spends credits or leaves the balance unchanged.

The reverse search and three counts use a constant amount of extra space
per history and linear work in the inspected suffix. The calculation
assumes this specific table and a final balance query. Refunds, partial
rollovers or a request for the first overage would require other logic.

Run `python3 -B check.py` with Python 3.10 or later. It checks both seeds
against chronological table replay, all single transitions, empty inputs,
ordered replies, consecutive resets and long histories.
