# Minutes to the next ferry

A transfer desk needs the wait from an incoming arrival until the
first ferry that allows enough time to change. Each synthetic connection
is a fixed 24-byte ASCII record.

```text
5 23:50 10 00:15 1111100
```

The first field is the arrival weekday, with Monday numbered 1. The next
three fields give the arrival clock, the minimum transfer in minutes
from 00 to 99, and the ferry clock. The seven digits flag sailing days
from Monday to Sunday. At least one day must be active. In the example,
the arrival is late on Friday and the next sailing is early on Monday.
The total wait is 2,905 minutes, including the transfer.

All clocks use the same local time with 1,440 minutes per day. The weekly
schedule repeats without exceptions and the ferry runs once per active
day. A connection that exactly meets the minimum is valid.

## Two ways to find the sailing

`convert` splits the fields, computes when the traveller is ready and
searches two copies of the weekly schedule to allow for wraparound.

`fast` subtracts corresponding clock digits directly. The ASCII offsets
cancel. If the resulting difference in minutes is g and the required
transfer is m, the earliest possible day offset is the ceiling of
(m - g) divided by 1,440. This can be two when a late arrival misses
a sailing just after midnight. The code checks the corresponding
weekday in the original record and searches forward, wrapping once
if needed. It assumes the exact input format and skips validation.

A uniform batch needs one calculation. Otherwise, if either the first
or middle record repeats, a local dictionary computes the wait once per
distinct record and restores the original order. These probes can miss duplicates
elsewhere. The extra scans and dictionary can cost more than direct
calculation on short or mostly distinct batches.

`unique` advances arrivals by 997 minutes modulo 10,080. These numbers
are coprime, so the weekday and arrival time distinguish all 8,192
records even before considering the other fields.

Run `python3 -B -bb check.py` to compare both implementations with a
day-by-day search, including all 127 nonempty service masks.
