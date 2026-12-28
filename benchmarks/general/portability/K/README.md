# Daily panels for regional weather stations

A district department assembles four panels from a station archive. Each panel
shows two readings and the number of hours reported by that sensor. Routing
metadata stays with the request. A report may be revised, so a station and day
alone never guarantee identical readings.

## Streams

Call `cases(seed)` to generate two streams using a local pseudorandom generator.
Each has 72 departments in six regions and 288 rows. A payload is the pair
`(rows, ())`. The second tuple is empty because every row needs a reply.
All readings are synthetic daily summaries.

- **Ordinary** gives each department three different local measures on day 3
  and a reference temperature panel from its shared regional station.
- **Adverse** gives each department four days of one local measure instead.
  Each panel refers to a different station and day combination. Dry days and
  missing readings may still coincide.

## Format

Each row is a tuple of 17 signed 31-bit integers. Positions 0 through 4 give the department,
station, day, measure and unit system. Days run from 0 to 3. System 0 uses
metric units and system 1 uses the alternate units below. Each three-field
group starts with a reporting hour count from 0 to 24, then the two readings
in the order shown. All field indices start at zero.

| Measure | Start | Two readings | Source scale | System 0 | System 1 |
| --- | --- | --- | --- | --- | --- |
| 0 | 5 | Minimum and maximum temperature | 0.01 °C | 0.1 °C | 0.1 °F |
| 1 | 8 | Wettest hour and total rain | 0.01 mm | 0.1 mm | 0.01 inch |
| 2 | 11 | Mean wind and peak gust | cm/s | 0.1 m/s | 0.1 mph |
| 3 | 14 | Minimum and maximum relative humidity | 0.1% | 1% | 1% |

`compute(row)` returns four integers giving the unit code, reporting hours and
the two values in display units. Codes 0 and 1 identify temperature, 2 and 3
rain, 4 and 5 wind, in system order. Humidity always uses 6. Each value rounds
once to the nearest display increment, with ties toward positive infinity.
One inch is 25.4 mm and one mile is 1,609.344 m. Zero hours means missing
data. Both displayed readings then become zero regardless of the stored
placeholders. Partial days use the readings as reported.

## Baseline and checks

`special(rows, requests)` uses a direct loop with fixed field offsets for
each system and measure. It converts values inline and returns every panel
in order. The input already contains the daily archive fields. Aggregating
hourly readings, transporting data and drawing panels are outside the task.

Run `python3 -B check.py` with Python 3.10 or later. The check uses exact
rational conversions on both streams for seeds 1 and 2. It also checks
rounding ties, missing readings, revised observations, index-only access,
reversed order and exact result types.
