# Scheduling regional weather display updates

A station reports once a minute. Several nearby display groups can subscribe
to the same station. The router decides which groups get a scheduled update
and which get an extra update between scheduled reports.

## Input and result

Each row contains nine plain integers in this order.

| Position | Field | Meaning |
|---|---|---|
| 0 | Station | Nonnegative local station number |
| 1 | Minute | Observation minute within the hour, 0 through 59 |
| 2 | Groups | Eight-bit subscription mask, with bit zero for group zero |
| 3 | Valid | Current observation accepted (1) or rejected (0) |
| 4 | Rain | Nonnegative rain gauge pulse count during this minute |
| 5 | Gust | Nonnegative peak wind speed in tenths of a metre per second |
| 6–8 | Previous observation | Valid flag, rain count and gust for the preceding minute at this station |

Each answer is a pair of disjoint integer masks in the order
`(scheduled, early)`. Rejected observations produce two zeros. Only
subscribed groups receive a report. Schedule times use the observation
minute, even for delayed delivery.

| Groups | Schedule | Extra updates |
|---|---|---|
| 0 and 4 | Every minute | None |
| 1 and 5 | Every 5 minutes | Rain starts or stops, or gust rises by at least 3 m/s |
| 2 and 6 | Every 15 minutes | Rain starts or stops |
| 3 and 7 | Minute zero | None |

Schedules begin at minute zero. A scheduled report takes precedence.
Extra updates require two consecutive valid observations. Any positive
rain count means wet. For instance, if all groups subscribe and rain starts
at minute five, groups 0, 1, 4 and 5 receive scheduled reports. Groups 2
and 6 receive early reports. The result is `(51, 68)`.

## Streams and baseline

Each case supplies 600 rows and an empty request tuple. Ten stations each
serve two to four neighboring groups. The ordinary hour has occasional
showers and gust changes, with reports ordered by minute then station.
The adverse hour uses more frequent wet/dry transitions, variable gusts
and shuffled delivery after buffering. Each row carries the previous
observation from station time, so arrival order never determines the event.

`compute` uses the minute and subscription bits directly. The batch baseline
`special` builds a 60-entry schedule on every call and looks up the masks
before applying observation-specific rules. It makes one pass and preserves
arrival order. Its auxiliary storage is fixed apart from the answers.

This synthetic policy routes display data. It assumes local quality checks
and preceding readings are already available. It models neither transport
retries nor changes since each group's last delivery.

Run `python3 -B check.py` here with Python 3.10 or later. The checks use a
separate group-by-group reference, both seeds, all subscription masks and
boundary cases for the schedules, validity flags and event thresholds.
