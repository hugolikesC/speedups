# Bike availability by station and hour

The synthetic dashboard follows 192 bike-share stations over 24 hours. It first
loads all 24 forecast columns for the opening overview. During each hour
a complete column of observations arrives before approval. A separate upload
revises a whole forecast column. The operator scrolls through eight-hour windows,
changes display settings, records maintenance and reviews all cells at day's end.
Live pages include row and hour headers and a detail panel that repeats the
focused label. The final review also shows station alert thresholds. Some
uploads happen between repaints.

Each seed produces 10,205 inputs, 14,232 possible questions and 144 frames.
The 20 updates without requests and 124 visible pages give 19,676 requests.
A page can reach at most three questions per cell, two per station and one
per hour. That bounds the stream at 62,552 distinct question and frame pairs.
The final review uses current station settings even for past hours. The counts
model a display workload and have no forecasting or operational significance.

## Schema

All indices are zero-based. Switches are integer 0 or 1. The first four select
free docks instead of bikes, percentages, alerts and forecast fallback. Input 4
is the number of released hours (0–24). Next come 24 approval switches and five
integers per station. These are the enabled switch, installed docks (1–100),
unavailable docks (0–100), and minimum percentages for bikes and free docks
(both 0–100).
Two column-major matrices follow, observations then forecasts. Only these counts
can be missing, represented by `None`. Present counts range from 0 through 100.

Shared questions give usable capacity, the alert threshold rounded up to a
whole unit, and whether an hour is released and approved. Three more matrices
give each cell's source, selected count and label. A live zero beats a forecast.
Bike counts are capped at usable capacity. Labels use `!` below the threshold
and `~` for a forecast. Percentages round to nearest with halves up. A missing
reading displays `—` and a disabled or fully unavailable station displays `closed`.

## Specialist and checks

`special` keeps header answers current. It marks a cell stale for a data edit,
a row or column for a changed header, and the entire grid for a changed display
switch. These cover every dependency, including previously hidden readings.
The first request for any part of a stale cell refreshes all three answers.
Ordered gathering preserves duplicate requests. Each instance builds 808
bounded labels and keeps one answer slot and one flag per question. This
layout relies on the fixed schema and may do extra work for sparse queries
or edits to a source that stays hidden.

Run `python3 -B -bb check.py` with Python 3.10 or newer. It compares both seeds
against fresh recursive evaluation on every page, checks every question again
in reverse order and exercises branch changes, missing data and rounding.
