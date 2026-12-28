# Restoring a carton line status display

A dashboard reloads the most recent checkpoint for each packing line and
replays the equipment reports received since then. It needs one final panel
state per history in the original order. It does not track time in each mode
or send commands to the machines.

## Encoding

Stations 0 through 3 are the infeed, labeler, case sealer and stacker.
Each reports one absolute mode, with 0 for idle, 1 for running, 2 for
waiting for material and 3 for blocked downstream. A state packs four
two-bit modes into one byte, starting with the infeed in the low two bits.
The event code is four times the station number plus its reported mode.
Every report replaces just one pair of bits. All 16 events are valid in all
256 states and none resets the entire panel.

For example, state 85 means all four stations are running. Reports 2, 11,
1 and 12 put the infeed into waiting, mark the sealer blocked, return the
infeed to running and mark the stacker idle. The labeler keeps its initial
mode. The final modes are 1, 1, 3 and 0, which encode state 53.

## Synthetic histories

Each seed mixes 40 live refreshes of 0–12 reports, 24 reconnects of 24–240
reports and 16 archive replays of 2,048–6,144 reports. The checkpoint
generator chooses all running with probability 60%, all idle with 20% and
a uniformly drawn panel otherwise. The four sources supply reports in
proportions of 4, 3, 2 and 1 in expectation. Three quarters of draws confirm
the current mode. The remainder resample running, waiting, blocked and idle
with probabilities 70%, 15%, 10% and 5%. These are illustrative assumptions.
The generator does not model physical interactions between stations.

## Specialist and limits

Scan backward with a four-bit mask of stations still missing a report.
Apply the supplied transition for the first event encountered for each
station. Later reports in chronological order overwrite earlier ones for
the same station, and updates to distinct stations commute. This leaves
unreported stations at their checkpoint values. Stop when the mask empties
or the history ends.

The specialist performs at most four table lookups per history. If a station
never reports, it reads the entire history. It uses constant working space
per history beyond the returned tuple. The rule requires absolute reports
on independent fields. Relative changes or events affecting several stations
would need a different replay method.

Run `python3 -B check.py` with Python 3.10 or later. It compares the result
with forward table replay and an independent four-indicator model.
