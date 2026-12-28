# Regional weather station previews

A dashboard editor displays 16 station cards in a fixed order. When the user
edits a display option, the panel redraws every card. The caller already
knows the station from its position and supplies the label and unit symbols.
Each row contains the options and one station report. Its answer is the
three integers needed to typeset temperature, wind and precipitation.

## Row format

All fields are plain integers. Indices start at zero.

| Index | Meaning |
| --- | --- |
| 0 | Temperature selection, 0 current, 1 past 24-hour low, 2 past 24-hour high |
| 1 | Wind selection, 0 mean, 1 peak gust |
| 2 | Precipitation window, 0 past hour, 1 past 24 hours |
| 3 | Display units, 0 metric, 1 US |
| 4–6 | Current, low and high in tenths of a degree Celsius, −800 to 600 |
| 7–8 | Mean wind and peak gust in tenths of a metre per second, 0 to 1,000 |
| 9–10 | Hourly and daily precipitation in tenths of a millimetre, 0 to 20,000 |

A reading of −9999 means unavailable. A missing selected reading produces
−9999 only in its own output position. Known extrema bracket the current
temperature, peak gust is at least the mean and daily precipitation
includes the hourly amount.

Metric answers use tenths of a degree Celsius, whole kilometres per hour
and tenths of a millimetre. US answers use tenths of a degree Fahrenheit,
whole miles per hour and hundredths of an inch. Round to the nearest
display increment with ties toward positive infinity. The conversions
use exactly 1,609.344 metres per mile and 25.4 millimetres per inch.

For example, row `(0, 0, 0, 1, 100, -400, 300, 100, 250, 254, 508)`
produces `(500, 22, 100)`, displayed as 50.0 °F, 22 mph and 1.00 in.

## Sessions and checks

`cases(seed)` generates synthetic station offsets, exposure, regional
conditions and occasional missing channels. Each stream begins with the
same panel, followed by 17 edits to one option at a time. Both follow the
same option sequence and contain 288 rows. Requests are always empty.

* In the ordinary session the latest reports stay on screen. Between
  redraws there is a one-in-three chance of a new live reading at one site.
* In the adverse session the editor also scrubs through archived days.
  Every redraw brings a new report for every site.

`compute(row)` selects and converts one card. The `special(rows, requests)`
baseline performs the same work in a single loop, preserving duplicates
and order. It uses constant work per row and linear space for the output.
The reports already contain the extrema and accumulations. This example
models numeric display only, excluding sensor processing and graphics.

Run `python3 -B check.py` with Python 3.10 or later. It compares both
implementations with independent rational arithmetic on seeds 1 and 2,
reversed streams and every display option combination on edge readings.
