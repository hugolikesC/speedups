# Cascade makes repeated queries cheaper on a fixed table

A dashboard tracks events by time, status and region. A reader moves a slider and asks how many events in the new time window have a particular status, excluding two regions. The bounds and exclusions change with each request. Which part of the work can the dashboard do just once?

On 12,000 generated events, Cascade answered that question in **8.24 microseconds per query**. A direct Python loop took 1,212.95 microseconds and an indexed SQLite database in memory took 470.90. A Python implementation written for this particular question was fastest at 1.75 microseconds. The **147.21×** speedup compares Cascade with the direct loop on this count alone. It includes query validation and planning on a table already in memory.

## Turn membership into arithmetic

Give each event one bit at its position in the input. For a column with two possible statuses, Cascade builds two maps. For 24 regions it builds 24 more. Each map has a one wherever that value occurs. Cascade fills byte arrays as it visits the rows and converts the arrays to Python integers once.

The timestamps are already sorted. Binary searches find the first row in the window and the first row beyond it, including ties at the lower bound and excluding ties at the upper bound. Combine the two forbidden region maps with a bitwise OR. Clear those positions in the chosen status map, keep only the bits in the time window and count the ones left. Excluding a region twice has the same effect as excluding it once.

This works because every bit refers to the same event across all the maps. Python runs the bit operations in native code, but the work still grows with the number of rows. A column with n rows and c distinct values can require n × c bits before object overhead. Each bitmap column admits up to 64 distinct values. Counts with unsupported conditions use the ordinary ordered matcher.

## When setup pays

Building and validating the table with all the benchmark indexes took a median **25.85 ms**. Each count saved about 1.20 ms against the loop. Charging the entire build to this workload gives an estimated break-even point of 22 counts. Updating the source requires a fresh snapshot.

A separate timing included one fresh build and 288 requests, with 48 each for lookups, short time windows, narrow value bands, grouped totals, counts and early stops.

| Implementation | Build plus all 288 requests |
| --- | ---: |
| Direct Python scans | 179.43 ms |
| Cascade | 31.84 ms |
| Indexed SQLite | 145.86 ms |
| Specialized Python indexes | 13.12 ms |

Cascade was **5.64× faster than direct scans** on the mix. The specialized code knows all six query shapes in advance and skips input validation and copying. For the dashboard count it stores sorted times by status and by status-region pair, then subtracts counts for distinct exclusions. The results favor specialization for a fixed set of familiar queries.

A filter that stopped after eight common matches took only 2.08 microseconds in a loop versus 11.24 in Cascade. Little work remains to skip when the first few rows satisfy the request. For a fixed query, reusing a prepared plan can also help. It reduced the count time from 8.24 to 5.18 microseconds.

[The range challenge](CHALLENGE.md) adds a second numeric interval. It measures how time windows, value bands and batch size change the winner.

## Reproduce the measurements

Run from this directory with Python 3.10 or later and the standard sqlite3 module.

```sh
python3 -B check.py
python3 -B bench.py --rows 12000 --queries 48 --repeat 5 --seed 2026 --sqlite --json
```

These are wall-clock measurements on synthetic data with CPython 3.15.3 and SQLite 3.55.0. The benchmark checks answers against independent scans, rotates the execution order and reports medians of five batch averages. Fixture generation, interpreter startup and JSON transport are excluded. See [the timing samples](sample.json) and [the index guide](README.md).