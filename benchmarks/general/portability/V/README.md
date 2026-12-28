# First appearance of a gust band

A regional weather chart marks when each station first reported a quarter-hour
peak in a requested speed band. It uses the band of the peak alone. A stronger
gust can skip a band entirely.

Each row holds the start minute, station number from 0 through 11, and three
successive five-minute gust maxima in tenths of a metre per second. Readings
are nonnegative integers. Bands 0 through 4 cover intervals of 5 m/s starting
at zero, including the lower edge and excluding the upper edge. Band 5 covers
25 m/s and above. These are plotting intervals.

A request is six times the station number plus the band. For example, a peak
of 153 at station 7 is 15.3 m/s in band 3, giving key 45. Return the first
zero-based row index for each key in request order, or −1 when absent. Row
order breaks ties. Chronological input makes the first match the earliest.

## Synthetic days

Each case has 96 reporting periods and 12 stations, giving 1,152 rows in
time order. A seeded daytime wind pattern combines with station exposure,
local variation and a gust front that reaches successive sites ten minutes
apart. Station 0 is sheltered and station 11 is exposed.

- The ordinary chart requests all six bands for four representative stations.
  The front crosses the network in the late afternoon.
- The adverse chart requests the top three bands for all stations after a
  short evening surge. These 36 searches can reach late records or find no
  match. The sheltered site never enters the highest band in either case.

## Reference and limits

The specialist builds a fresh 72-entry table and fills each slot only at the
first occurrence. Its work is linear in the record and request counts plus
table initialization. Direct addressing depends on the fixed numbering and
band definitions. The synthetic readings illustrate lookup behavior and
do not model a particular region.

Run `python3 -B check.py` here using Python 3.10 or later. The checks use
seeds 1 and 2, a separate threshold-based classification and a linear search
for every request. They also cover ties, band edges, repeated requests,
missing keys and changes in row order.
