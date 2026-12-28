# Packaging line equipment modes

A plant dashboard takes a checkpoint of the last reported mode at each
station on a packaging line. To refresh the display, it applies the
reports received since that checkpoint. Each history is independent.
The result is one final display byte per history in input order.

The feeder, filler, sealer and labeller are stations 0 through 3. Modes
0 through 3 mean standby, setup, paused and running. Station i occupies
bits 2i and 2i + 1 of the display, starting at the least significant bit.
All 256 combinations are valid observations.

Event 4i + m sets station i to mode m and leaves the other three unchanged.
Even event zero updates just the feeder. For example, starting at 255,
reports 1, 10, 4 and 3 leave the feeder running, the filler on standby,
the sealer paused and the labeller running. The result is 227. Without
reports the checkpoint is the answer.

## Inputs

Each seed generates 64 distinct checkpoints, including 0, 1, 254 and 255.
Sixteen recent checkpoints have 0–95 reports each. The other 48 have
768–2,303. The synthetic controllers send batches of 1–5 reports with
occasional longer backlogs. A mode may persist across reports or change
during a batch. Some histories omit a station entirely. Its last known
mode stays on the display.

## Manual implementation

Only the last report from each station can affect the final display.
Updates to different stations commute because they write disjoint bits.
Each call builds a translation table mapping event bytes to station
numbers. For each history the implementation translates up to the last
128 reports and searches backwards for each station. If a station is
missing and there is an older prefix, it translates the complete history
once and continues the searches there. Each station found requires one
lookup in the supplied transition table.

A quiet station can require a full scan and a temporary byte per report.
The 128-report window only controls when to expand the search. Correctness
does not depend on the traffic pattern. This method requires absolute
mode reports and a final display only. It cannot reconstruct the sequence
of changes or infer whether a silent controller is still running.

Run `python3 -B check.py` here with Python 3.10 or later. The checks cover
both seeds, chronological replay, every individual transition, missing
stations, window boundaries, empty inputs and retained answers.
