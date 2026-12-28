# Regional weather station status pages

A regional dashboard exports one complete table every minute. Every station
gets a row even when its report is old or a sensor is unavailable. Each row
carries the latest known report. The exporter preserves page order and the
station order within each page.

## Input and output

Each input is a tuple of eight integers in the following order.

| Field | Meaning |
| --- | --- |
| Station | Positive station code |
| Page minute | Nonnegative time of export |
| Report minute | Time of the last report, from zero through the page minute |
| Validity | Mask from 0 to 7. Bits of value 1, 2 and 4 enable temperature, wind and rain respectively |
| Temperature | Hundredths of a degree Celsius from −10000 to 10000 |
| Wind | Nonnegative centimeters per second |
| Earlier gauge | Nonnegative cumulative bucket tips one hour before the report |
| Latest gauge | Nonnegative cumulative bucket tips at the report |

Each output contains the station code, status, report age in minutes,
temperature in tenths of a degree Celsius, wind in tenths of a kilometer
per hour and rain in tenths of a millimeter. Round temperature and wind
to nearest, with ties away from zero. One bucket tip represents 0.2 mm.

Age is page minute minus report minute. At age 15 or more, status 2 hides
all three measurements. Otherwise status 0 means complete and status 1
means at least one measurement is unavailable. Use −9999 for each missing
measurement. A decreasing gauge makes rain unavailable even if its bit
is set. These readings cannot reveal a reset if the gauge has already
caught up. Rain uses the hour ending at the report, so its window remains
fixed while a station is silent.

For example, input (101, 70, 67, 7, −125, 250, 8, 11) yields
(101, 0, 3, −13, 90, 6).

## Traffic and reference

Each seeded stream contains 20 pages of 24 stations. The ordinary network
reports every five minutes with different station offsets. During a
synthetic storm the adverse network reports every minute with more wind
variation, rain and sensor outages. Both streams include a communications
gap and a gauge restart. A minute-by-minute simulation supplies the gauge
history. All quantities are synthetic and the freshness rule belongs to
this dashboard.

The request tuple is empty. The hand implementation unpacks each input
row and builds every output in one pass, with separate handling for stale
and incomplete reports. It takes linear work and linear space for the
answers. No station history or cache is needed during export.

Run `python3 -B check.py` in this directory with Python 3.10 or newer.
The checks independently verify rounding, availability, page order, exact
types and retained answers for both seeds and boundary cases.
