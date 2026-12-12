# A rolling hour of weather observations

`records.cases(seed)["weather-window"]` returns 145 flat dictionaries from
a synthetic weather mast. The mast makes 144 observations at five-minute
intervals. After a radio outage, an archive replay adds one more report.

Each report starts with the mast exposure, elapsed minutes, sample count
and one-hour rainfall. A service note appears during an outage. The remaining
keys identify readings by age. For example, `0m/air (0.1 °C)` holds the
latest temperature in tenths of a degree and `5m/air (0.1 °C)` holds the
previous one. The window grows to twelve samples, then drops the oldest
on every update. This keeps field names familiar while the values shift.

A passing front cools the air, lowers pressure and brings stronger winds and
rain. The model uses integer measurements and small seeded variations. The
`gusty` display flag turns on at a gust of 80 tenths of a metre per second.

## Missing readings and field order

- A missing wind packet sets `wind_online` to false and omits speed, gust,
  bearing and the gust flag for that sample.
- When the rain gauge is offline, its measurement is present as `None`.
  A backup contact reports `wet` as integer 0 or 1. The main gauge uses
  booleans. The hourly total stays null until all twelve amounts are known.
- Wind and rain packets enter each sample in arrival order. Live reports
  show the newest sample first. On reconnection the archive publishes the
  same readings oldest first. This changes the required bytes even though
  the dictionaries compare equal.

## Check

Run `python3 -B check.py` with Python 3.10 or later. The check reconstructs
the history from live observations, verifies rolling totals and checks
insertion order and exact types through compact UTF-8 JSON round trips.
It prints a SHA-256 digest of the concatenated replies without line breaks.

| Seed | Total fields | Changed values under shared keys | Key set changed | Same keys in a different order | UTF-8 bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 17,176 | 9,485 / 17,002 | 28 | 94 | 372,371 |
| 2 | 17,176 | 9,525 / 17,002 | 28 | 113 | 372,376 |

Each comparison uses adjacent reports. For both seeds, 24 value changes
involve integers and booleans that compare equal in Python. The counts
describe generated observations and provide no runtime measurements.
