# Cascade speeds up repeated queries on ordinary Python rows

A dashboard often asks the same kind of question many times. How many events occurred in a time window, with a particular status, outside two regions? A loop reads rows until it passes the end of the window. Cascade prepares a fixed table once, then answers changing questions by combining indexes.

On a generated table of 12,000 events, that count took **8.24 microseconds per query** with Cascade, including validation and planning. The direct loop took 1,212.95 microseconds and indexed SQLite took 470.90. A specialized Python implementation designed for this one question was fastest at 1.75 microseconds. These are real in-process timings on synthetic data. The 147.21× ratio compares Cascade with the direct loop for this query shape.

## How a row becomes a bit

Number rows in their original order. For each distinct value of an indexed category, build a bitmap with a one at each matching row position. A column containing two statuses needs two such maps. A column with 24 regions needs 24 more. Cascade fills byte arrays and converts them into Python integers once, avoiding repeated reconstruction of large integers during the build.

The time column is already sorted. Two binary searches find the first included row and the first excluded row, even when many events share a timestamp. Intersect the maps for required values, combine the excluded maps by union and remove those positions. Restrict the answer to the time window and count the remaining one bits. Naming the same exclusion twice is harmless. With only exclusions, subtract the size of their union inside the window from the window length.

This calculation is exact because each row has its own bit. Queries can vary their bounds and categories without rebuilding the table. Python performs the integer operations in native code. Their cost still grows with the width of the maps. Each bitmap column supports up to 64 distinct values. Unsupported combinations use ordered row matching.

## Where the cost goes

Building the validated table and all benchmark indexes took a median **25.85 ms**. A simple estimate puts the break-even point near 22 count queries against the direct loop. That estimate charges the full build to counts alone. A separate measurement built a fresh table and ran 288 queries, including projection, grouped sums and a case where almost every early row qualifies.

| Implementation | Fresh build and mixed workload |
| --- | ---: |
| Direct Python scans | 179.43 ms |
| Cascade | 31.84 ms |
| Indexed SQLite in memory | 145.86 ms |
| Specialized Python indexes | 13.12 ms |

The mixed workload ran 5.64× faster than direct scans. The specialized implementation knows the exact request shapes in advance. For counting it keeps sorted timestamps for each status and each status-region pair, then subtracts the counts of distinct excluded regions. It skips copying and validating input. If that specialization fits the application, it is an attractive choice.

On the early-stop filter, a loop needed only 2.08 microseconds against Cascade's 11.24. Dense matches near the beginning leave little work for an index to skip. The table also consumes additional memory. Rebuild it when the source changes. Use ordinary scans when only a few inexpensive queries are expected.

## Reproduce the comparison

Run from this directory with Python 3.10 or newer and the standard sqlite3 module.

```sh
python3 -B check.py
python3 -B bench.py --rows 12000 --queries 48 --repeat 5 --seed 2026 --sqlite --json
```

The recorded run used CPython 3.15.3 and SQLite 3.55.0. Each workload has 48 requests. The benchmark checks exact results against independent scans before timing, rotates execution order and reports medians of five batch averages. Fixture generation, interpreter startup and JSON transport are excluded. [sample.json](sample.json) includes the raw timing samples. [README.md](README.md) explains the index choices and typed query rules.
