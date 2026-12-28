# Campground daily service staffing

A dispatcher receives an ordered worksheet of facilities. For each row the answer is the number of quarter-hour staffing blocks to reserve for the day. Round up once after adding all rounds for that facility. Two facilities with the same work estimate still need two answers.

A work order uses the decimal code `1000 * park + 100 * kind + minutes`. Park numbers are distinct integers from 1 to 99 and can have gaps. The final two digits give 1 to 99 staff minutes per round. For example, `2115` is a wash station in park 2 requiring 15 minutes per round.

## Work rules

Each park has four integer fields. The suffix in `open_2`, `campers_2`, `visitors_2` and `kitchen_2` is the park number without leading zeros. The two counts are forecasts from 0 to 9,999. The open and kitchen flags and the shared `late` flag are zero or one. A closed park requires no service.

| Kind | Facility | Daily rounds in an open park |
| --- | --- | --- |
| 1 | Wash station | One base round plus one per full group of 80 campers and visitors combined. Cap the extra rounds at four, then add the late round when enabled |
| 2 | Camp kitchen | Zero when the kitchen is closed or no campers are staying. Otherwise round the camper count divided by 60 up to a maximum of four rounds, then add the late round when enabled |
| 3 | Picnic area | Divide the day visitor count by 35 and round up, capped at four rounds |

Each frame applies all replacements before evaluating its roster. The ordinary stream follows corrections to one day's plan at six parks, including schedule changes, temporary closures and occasional changes in route order. The adverse stream covers successive days with fresh forecasts and new rosters.

## Reusing the shared calculation

Only three round counts per park connect the forecasts to individual work orders. The specialist marks a park for refresh when one of its fields changes. A change to late service marks every park. It recomputes each marked triple once after all changes, including updates made while a park was closed.

If the triple stays the same, every duration in that park gives the same final answer. For each possible round count r, a short table stores the rounded result for each duration d. Taking every r-th entry of a table of rounded minute totals gives exactly the value for r times d. The zero-round row contains zeros. The largest result is 40 blocks, so each entry fits in one byte.

A changed triple replaces three adjacent rows in a byte array indexed by work order code. An ordered gather preserves duplicates. A new roster always installs a new gather. An unchanged roster with unchanged triples reuses the previous immutable tuple. All tables and the field index are built inside each call.

A reusable runtime could let an application declare a group key, a shared calculation and a per-item projection. It could track reads of the shared calculation, compare its complete output after an edit, and skip dependent work when that output stays equal. A small bounded projection also permits tabulation. Observing a few equal replies alone cannot establish that factorization.

## Checks and limits

Run `python3 -B check.py` on Python 3.10 or later. It checks the direct calculation, a separate threshold-based calculation, the specialist, a hand-worked schedule and field and size limits.

| Stream and seed | Work orders | Park profiles affected, including setup |
| --- | ---: | ---: |
| Ordinary 1 | 6450 | 41 |
| Ordinary 2 | 6360 | 42 |
| Adverse 1 | 6158 | 180 |
| Adverse 2 | 6191 | 180 |

In the first ordinary stream, 23 frames changed exactly one field and kept the roster. Fifteen left the entire reply unchanged. One changed 114 positions. These are workload counts. Comparing a roster can still read every item, and assembling a changed reply costs one lookup per position. Sparse park codes can leave unused space in the byte array, which occupies at most 99,400 data bytes. Both table construction and release matter on short streams.
