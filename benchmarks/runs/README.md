# Repeated actions with exact accumulated costs

Each request gives a starting state and counted actions. BL builds an index of reusable paths for actions that have seen enough work. The total cost and final state must both match direct replay.

On the new applications the geometric mean speedups were 3.992× and 4.672× over finding cycles separately within each run on CPython 3.13 and 3.15 respectively. The handwritten specialists won most of their comparisons. See the [technical report](SUMMARY.md) for the tradeoffs and the [full results](RESULTS.md) for all alternatives, first replies and individual losses.

## Reproduce the comparison

Read the [shared protocol](../BULK.md) and [study plan](PLAN.md). The [frozen sources](sources.json) and [decision](choice.json) identify the selected [implementation](BL/README.md). From a trusted checkout, run the following commands in this directory. The report checks all four records. Replay additionally runs the methods without taking new timings.

~~~sh
python3 -I -B -S check.py
python3.13 -B ../bulk_trials.py runs --replay development-313.json test-313.json
python3.15 -B ../bulk_trials.py runs --replay development-315.json test-315.json
python3.13 -B ../bulk_trials.py runs --report
~~~

## Applications and controls

| Code | Role | Documentation |
|---|---|---|
| BH | Candidate | [Staged binary lifting for weighted runs](BH/README.md) |
| BI | Candidate | [Weighted runs with lazy cycle detection](BI/README.md) |
| BJ | Candidate | [Memoized weighted runs](BJ/README.md) |
| BK | Candidate | [Weighted runs on functional graphs](BK/README.md) |
| BL | Candidate | [Adaptive weighted walks](BL/README.md) |
| BM | Analysis | [Counted transition workloads](BM/README.md) |
| BN | Validation | [Checking repeated state transitions](BN/README.md) |
| BO | Audit | [Differential audit for weighted runs](BO/README.md) |
| BP | Controls | [Weighted transition baselines](BP/README.md) |
| BQ | Application | [Device power budget](BQ/README.md) |
| BR | Application | [Thermostat cycles](BR/README.md) |
| BS | Application | [Tabbed lines](BS/README.md) |
| BT | Application | [Conveyor shifts](BT/README.md) |
| BU | Application | [Elevator movements and stops](BU/README.md) |
| BV | Application | [Arcade streaks](BV/README.md) |
| BW | Application | [Queue backlog](BW/README.md) |
| BX | Application | [Label printer](BX/README.md) |
| BY | Application | [Drum counter](BY/README.md) |
| BZ | Application | [Irrigation meter](BZ/README.md) |
| CA | Application | [Billing credits](CA/README.md) |
