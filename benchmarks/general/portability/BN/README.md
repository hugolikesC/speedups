# Regional weather bulletin lookup

A weather desk needs one preferred temperature report for each requested
hour, district and processing mode. Several stations can supply the same
product. The incoming feed is already in priority order. The answer is
the zero-based index of its first matching row, or −1 if unavailable.
Every request gets a result, including repeats.

## Feed and priorities

A row contains seven integers in this order.

1. Hour within a four-hour window, from 0 through 3 with 3 newest
2. District from 0 through 23
3. Product mode, with 0 for latest, 1 for hourly mean and 2 for hourly high
4. Station number, four per district
5. Delivery delay in seconds
6. Number of available five-minute readings, from 8 through 12
7. Temperature in tenths of a degree Celsius

The synthetic feed orders reports by newest hour, then product mode.
For live readings the lowest delay wins. Summaries favor the most complete
record and then the lowest delay. A lower station number breaks ties.
Delivery and completeness change each hour, so the preferred station
can change over time or across products. A mean requires at least nine
readings and rounds down to a whole reporting unit. A high requires all
twelve readings. The latest reading is always present at reporting sites.

The request integer is 72 times the hour plus 3 times the district plus
the mode. For example, 160 asks for the previous hour's mean in district
5. The station number is deliberately absent because several stations
can serve that slot.

## Jobs and baseline

Each snapshot has a district with no reports in the latest hour.
The ordinary bulletin requests the latest reading and both prior-hour
summaries for all 24 districts. The adverse case is a smaller live-only
refresh for the 12 districts in the affected half of the region. Building
a full directory can be unnecessary for such a short queue. The cases
use separate synthetic feeds and seeded request orders.

The baseline fills a new 288-slot list backwards so that an earlier
duplicate overwrites a later one. It returns −1 for unfilled slots and
out-of-range request integers. It requires one pass over the rows and
one pass over the requests. The small bounded slot range makes direct
indexing practical. The feed order is authoritative for a snapshot.
A change in station priorities requires an updated feed.

Run `python3 -B check.py` in this directory using Python 3.10 or later.
The checks compare full ordered replies with a forward search that
decodes each request and compares the three raw fields.
