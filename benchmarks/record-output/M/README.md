# Station displays and timetable edits

`workload.cases(seed)` builds two streams of full snapshots from fictional transit data. Each snapshot contains a map from names to version numbers and a dictionary of the active JSON values. Versions are local to a stream. A version always has the same serialized content, even when it returns under a different name or after an absence. Setup constructs all snapshots before serialization.

## Station displays

Eight platforms each show four upcoming departures on two screens. Both screens refer to the same version for the same row. Every minute the countdowns change and expired departures leave the board. Reports arrive in shuffled platform order. Two polls repeat a minute, one screen goes offline for three minutes and a lift notice periodically replaces the last row on another platform.

The 24 snapshots have 60 or 64 names and 32 active versions each. The notice disappears and returns three times. Most departures change between consecutive minutes.

## Timetable edits

Eight routes each have outbound and return schedules for weekdays, Saturdays and Sundays. Each schedule gives ordered stops, offsets from departure, start times in minutes after midnight and an optional note. A planner shifts one direction at a time on four routes. Two reviews save an unchanged draft and two restore a withdrawn version.

A holiday calendar initially shares Sunday schedules. Two routes switch to Saturday schedules. The planner tries a diversion in both directions, undoes one, renames the calendar and finally removes it. The 21 snapshots have 48 or 64 names. Most schedules survive an edit unchanged.

## Reproduce

~~~sh
python3 -B check.py
~~~

The standard-library checks use seeds 1 and 2. They verify countdowns, schedule changes, snapshot isolation and exact JSON for each recurring version. Full outputs sort names before escaping, preserve payload field order and include one trailing newline.

| Stream | Bytes for seed 1 | Bytes for seed 2 |
|---|---:|---:|
| Station displays | 151,573 | 151,500 |
| Timetable edits | 550,730 | 540,460 |

The model assumes the producer already assigns reliable versions. It excludes feed ingestion, version discovery, transport delays and rendering on physical screens. The byte totals describe the inputs to the study and make no performance claim.
