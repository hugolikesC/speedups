# The first minimum in each interval

The input series stays fixed while requests specify intervals in any order. CC uses a sparse table over 32-item blocks and checks the edges when a block winner falls outside the query.

On the new applications the geometric mean speedups were 2.188× and 2.149× over a 64-item block index on CPython 3.13 and 3.15 respectively. The handwritten specialists won most of their comparisons. See the [technical report](SUMMARY.md) for the tradeoffs and the [full results](RESULTS.md) for all alternatives, first replies and individual losses.

## Reproduce the comparison

Read the [shared protocol](../BULK.md) and [study plan](PLAN.md). The [frozen sources](sources.json) and [decision](choice.json) identify the selected [implementation](CC/README.md). From a trusted checkout, run the following commands in this directory. The report checks all four records. Replay additionally runs the methods without taking new timings.

~~~sh
python3 -I -B -S check.py
python3.13 -B ../bulk_trials.py lookups --replay development-313.json test-313.json
python3.15 -B ../bulk_trials.py lookups --replay development-315.json test-315.json
python3.13 -B ../bulk_trials.py lookups --report
~~~

## Applications and controls

| Code | Role | Documentation |
|---|---|---|
| CB | Candidate | [First minimum by block](CB/README.md) |
| CC | Candidate | [Leftmost minima with a blocked sparse table](CC/README.md) |
| CD | Candidate | [Online range minima with adaptive indexing](CD/README.md) |
| CE | Candidate | [Range minima with a 16-way segment tree](CE/README.md) |
| CF | Candidate | [First minima with lazy block lookup](CF/README.md) |
| CG | Analysis | [Static range-minimum workload statistics](CG/README.md) |
| CH | Validation | [First-minimum reference and workload validator](CH/README.md) |
| CI | Audit | [Differential audit for range minima](CI/README.md) |
| CJ | Controls | [Leftmost range minima](CJ/README.md) |
| CK | Application | [Rolling weather lows](CK/README.md) |
| CL | Application | [Meter floor](CL/README.md) |
| CM | Application | [Terrain profile](CM/README.md) |
| CN | Application | [Strip inspection](CN/README.md) |
| CO | Application | [Order windows](CO/README.md) |
| CP | Application | [Machine status](CP/README.md) |
| CQ | Application | [Daily shelf prices](CQ/README.md) |
| CR | Application | [Operations log windows](CR/README.md) |
| CS | Application | [Sparse latency floors](CS/README.md) |
| CT | Application | [Batch schedules](CT/README.md) |
| CU | Application | [Strip local lows](CU/README.md) |
