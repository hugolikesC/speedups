# First parcel delivered an hour late on each route

A dispatcher reviews a week of completed deliveries. Each report cell asks for the first parcel scanned at least 60 minutes late on a route, grouped by the day it was due. The report covers eight routes per day, newest day first. An empty cell returns -1. A match is the zero-based position in the scan log.

## Records and keys

Each record holds the scan minute, a unique parcel sequence number, the promised minute and a route number from 1 to 99. Minutes are nonnegative integers from a common origin with 1,440 minutes per day. The log is ordered by scan minute and then parcel number. A delivery after midnight still belongs to its promised day.

The projection packs three fields as 1,000 times the promised day plus 10 times the route plus the delay band. Band 0 covers early or punctual deliveries, band 1 covers delays of 1 through 59 minutes and band 2 covers longer delays. All report cells request band 2.

## Synthetic weeks

Both cases start with the same five days for a given seed. Each route normally has 18 to 24 stops with deadlines spaced across an eight-hour shift starting at 9 am. Each target scan falls between 22 minutes before and eight minutes after its deadline. The route takes 15 to 18 minutes per stop, so a backlog can push scans later. One randomly chosen route incurs a delay of 85 to 115 minutes near its midpoint each day.

The ordinary week keeps that schedule. In the adverse week a surge brings each route to 36 through 42 stops on each of the last two days. The deadline window stays fixed, so work can spill into the evening. The resulting logs have at most 1,632 records for 56 requests. This synthetic queue omits cancellations, retries and multiple drivers on one route.

## Baseline and checks

The baseline builds a fresh dictionary in scan order. For a report requesting only band 2, it skips deliveries less than an hour late and stores the first qualifying index per promised day and route. Dropping the common last digit preserves equality among those keys. For other requests it indexes the complete projection. It looks up each request in order, including repeats and misses.

Run `python3 -B check.py` with Python 3.10 or later. The check decodes each request independently and scans for the first matching record. It covers both weeks for seeds 1 and 2, exact output types, timestamp ties, midnight, delay boundaries and absent cells.
