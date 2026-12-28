# Live top-k rankings

Each batch replaces scores for a subset of IDs. The answer lists the best k IDs in order, with smaller IDs first on ties. AP keeps a sorted reserve and checks whether its cutoff still guarantees a full answer.

On the new applications the geometric mean speedups were 11.977× and 13.113× over selecting from a heap on every request on CPython 3.13 and 3.15 respectively. The handwritten specialists won most of their comparisons. See the [technical report](SUMMARY.md) for the tradeoffs and the [full results](RESULTS.md) for all alternatives, first replies and individual losses.

## Reproduce the comparison

Read the [shared protocol](../BULK.md) and [study plan](PLAN.md). The [frozen sources](sources.json) and [decision](choice.json) identify the selected [implementation](AP/README.md). From a trusted checkout, run the following commands in this directory. The report checks all four records. Replay additionally runs the methods without taking new timings.

~~~sh
python3 -I -B -S check.py
python3.13 -B ../bulk_trials.py sets --replay development-313.json test-313.json
python3.15 -B ../bulk_trials.py sets --replay development-315.json test-315.json
python3.13 -B ../bulk_trials.py sets --report
~~~

## Applications and controls

| Code | Role | Documentation |
|---|---|---|
| AN | Candidate | [Exact top k with indexed heaps](AN/README.md) |
| AO | Candidate | [Exact top k with cached block rankings](AO/README.md) |
| AP | Candidate | [Exact top k with a sorted reserve](AP/README.md) |
| AQ | Candidate | [Blocked winner tree](AQ/README.md) |
| AR | Candidate | [Exact top k with a reserve](AR/README.md) |
| AS | Analysis | [Describing batched top-k workloads](AS/README.md) |
| AT | Validation | [Exact top-k reference and sample validator](AT/README.md) |
| AU | Audit | [Exact top-k audit](AU/README.md) |
| AV | Controls | [Exact top k after score changes](AV/README.md) |
| AW | Application | [League table](AW/README.md) |
| AX | Application | [Store stockouts](AX/README.md) |
| AY | Application | [Transit delay board](AY/README.md) |
| AZ | Application | [Hottest device](AZ/README.md) |
| BA | Application | [Dispatch queue](BA/README.md) |
| BB | Application | [Camera frame preview](BB/README.md) |
| BC | Application | [Quiz standings](BC/README.md) |
| BD | Application | [Warehouse top movers](BD/README.md) |
| BE | Application | [Resource requests](BE/README.md) |
| BF | Application | [Video charts](BF/README.md) |
| BG | Application | [Event ratings](BG/README.md) |
