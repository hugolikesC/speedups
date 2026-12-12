# Household meter reports and display updates

[The workloads](cases.py) use invented readings. Each stream has its own seeded generator. Untimed setup builds each stream’s request lists and freezes the electricity readings before evaluation. The two streams use different ID conventions.

## l-electricity-reports

Each week a household portal exports the last four complete weeks of usage, oldest day first. There are 49 reports of 28 rows each. Consecutive reports share 21 days, but a day occurs only once within a report.

An ID such as `W04-2` selects the second day of week four in the current reporting year. Each day has 48 half-hour increments in whole watt-hours. The synthetic profile includes background loads, morning and evening use, a later weekend start and occasional appliance use.

Each result is a CSV row giving the ID, daily total, consumption from 16:00 up to 21:00, largest one-hour consumption and its earliest start time. The three energy figures use watt-hours. The 47 possible one-hour windows start on half-hour boundaries and stay within the day. The calendar assumes 52 seven-day weeks with no clock changes.

## l-water-display

A device replays four five-minute watering cycles. Each list holds one minute of readings at one sample per second. Flow pauses at the start of each cycle and then varies slightly around a steady rate. The cumulative register usually advances during flow. Equal readings occur in short runs.

The eight-digit ID is the volume in whole decilitres, including leading zeros. Rendering takes a digit lookup per position and sets the decimal point after the fourth digit. For example, `00123456` displays `0012.3456` cubic metres. The answer is eight bytes in display order. Bits 0 through 5 represent the six outer bars clockwise from the top, bit 6 the middle bar and bit 7 the point. The register never rolls over in this example.

## Check

Use Python 3.10 or later and the standard library.

```sh
python3 -B check.py
```

The checks replay both seeds, compute energy from differences of cumulative totals and decode the display bytes back into readings. They cover tied peaks, interval boundaries, all ten digit shapes and the position of the decimal point.
