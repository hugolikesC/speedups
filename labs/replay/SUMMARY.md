# Reuse work when a data pipeline changes

Across 18 evaluations of a 41-step telemetry pipeline, recording and reusing exact results cut compression calls from **288 to 65**. Median elapsed time for the sequence fell from **499.11 ms** with a direct rerun to **119.47 ms** with a full-graph update. The median of the eight paired speed ratios was **4.11×**. A specialized dictionary that cached just compression was faster still, at **108.45 ms**.

## What changed

The [engine](replay.py) computes a key from the operation, version, parameters and the exact content on each named input. Each recorded key points to an output digest and a checked payload in SQLite. Two independent steps that produce the same value can share that payload. A restart can reuse earlier results from a database file. Strict replay fails on a missing record and calls no handlers.

A live session also knows which steps consume each output. It processes edits in dependency order and stops along a path as soon as the result stops changing. Editing whitespace in one descriptor ran its normalizer and **none of the other 40 handlers**. Changing one batch ran five handlers, including one compressor. Reverting that edit used five records with zero executions.

## Measured work

These are wall-clock measurements of real CPU work on synthetic data. Each complete graph describes 16 shards of 65,536 bytes. A compressor generates a shard from a descriptor, compresses it, checks decompression and returns metadata. Later steps validate groups and build a report. The benchmark produces no external archive.

| Method over 18 runs | Steps visited | Handlers executed | Compressions | Median ms |
|---|---:|---:|---:|---:|
| Direct, trusted graph order | 738 | 738 | 288 | 499.11 |
| SQLite, compression checkpoints only | 738 | 515 | 65 | 123.50 |
| SQLite, full graph update | 738 | 129 | 65 | 119.47 |
| Specialized compression dictionary | 738 | 515 | 65 | 108.45 |
| Recompute all descendants of edits | 386 | 386 | 182 | 314.48 |
| Live SQLite session | 351 | 129 | 65 | 114.09 |
| Descendants with compression dictionary | 386 | 269 | 65 | 108.71 |

The last three methods receive identical lists of replacements. The live session achieved a **2.70×** median paired speedup over recomputing all descendants. The specialized dictionary has a simpler job. It knows the compression schema, passes references directly and retains state only inside the process.

## Costs and limits

The sequence includes a cold start, an unchanged run, five edits with resets and six revisits. The cold direct run took 29.48 ms and update took 30.55 ms. The first one-shard edit took 30.49 ms and 2.58 ms respectively. Replacing all shards required all 41 handlers. Reuse helps most when old work is expensive and remains valid.

Each trial starts with empty in-memory stores. Separate median setup costs were 0.106 ms for full update and 0.592 ms for the live session, including its topology index. Constructing all six workflows took 0.317 ms and discovering the 18 patches took 0.786 ms once. The main timer includes graph planning for full updates, edit scheduling, writes and reading the final report. It excludes setup, interpreter startup and verification. All **1,152** timed evaluations matched the direct interpreter at every node.

The [disk example](csv_example.py) still reads and hashes every input byte. On four files of 2,048 rows, an unchanged rerun beat direct streaming by 3.87×, but the six-call sequence was effectively tied at 0.99×. Cheap calculations can also lose to a simple in-memory queue. The cache retains history, so there is no general memory saving. Handlers must be deterministic and all relevant settings and versions must be declared.

## Reproduce

Run from this directory. The measurements used CPython 3.15.3, SQLite 3.55.0 and zlib 1.2.12. Results vary with system load. The [guide](README.md) covers the contracts and baselines.

~~~sh
python3 -B check.py
python3 -B bench.py --count 16 --size 65536 --trials 8 --json
python3 -B csv_bench.py --files 4 --rows 2048 --trials 4
python3 -B sparse.py --trials 4
~~~
