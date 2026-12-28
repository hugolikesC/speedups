# Rainfall reports from regional stations

Produce one result per incoming five-minute observation, including every
revision in delivery order. This is an audit log. A correction adds a new
result and leaves the earlier one intact.

Each row contains seven integers in this order.

| Field | Meaning |
| --- | --- |
| Station | Station number |
| Minute | Start of the interval in minutes from the beginning of the run |
| Revision | Zero for the original report, one for a correction |
| Tips | Number of tipping bucket pulses |
| Scale | Positive micrometres of rainfall per pulse |
| Gauge | Depth from a separate weighing gauge in micrometres |
| Manual | Reviewed depth in micrometres |

Tips, gauge and manual values use −1 for missing. Zero means an observed
dry interval. The first three fields identify the record. Selection uses
the remaining fields.

The reply is a tuple of depth in tenths of a millimetre, source and
comparison flag. Use the first available source in priority order. A
manual reading has code 3, bucket depth (tips times scale) has code 1
and the weighing gauge has code 2. Round to the nearest 100 micrometres,
with halves rounded up. If all sources are missing, return `(-1, 0, -1)`.

When using the bucket with a gauge reading available, flag 1 if the
unrounded depths differ by more than one pulse, otherwise 0. Use −1
when skipping comparison. This tolerance is an example reporting rule.
For example, `(4, 55, 0, 2, 250, 750, -1)` gives `(5, 1, 0)`. Changing
750 to 751 changes only the flag to 1.

## Inputs and baseline

Both synthetic streams cover six stations over six hours. Each has 432
original reports and 12 revisions, with no separate requests. Each
station carries residual rain forward between bucket tips. The separate
gauge adds small measurement errors. Gaps, delayed pulse counts and manual
reviews of duplicate pulses exercise the selection rules.

The ordinary archive groups results by station and interval through dry
spells and a passing shower. The adverse live feed interleaves stations
during variable heavy rain. Corrections arrive one to five intervals late.
These are synthetic reporting scenarios with no forecasting or calibration
model.

The baseline processes each row once, inlining the rules and returning a
constant tuple for confirmed dry intervals without a manual reading. It
uses linear output space and constant working space beyond the reply list
and its conversion to a tuple. Run `python3 -B check.py` with Python 3.10+
to check both streams against a separate reference and test boundary cases.
