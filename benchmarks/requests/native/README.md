# Accelerate checked nested queries

[Results](RESULTS.md) · [Protocol](PLAN.md) · [Direct C memo](direct/README.md) · [Dependency tracking](masked/README.md) · [Independent validation](audit/README.md)

The [Python engine](../../../docs/nested.md) handles calculations whose data dependencies can change between calls. A function may read input values and ask lower-numbered questions. The new extension records the dependencies of the current answer, including children, and records when each group of inputs last changed. A stored answer can remain useful even when a caller changes many unrelated values or asks no questions for a while.

## What changed?

Across the most recent 22 known streams the checked native engine took 62.727 ms on CPython 3.13 and 54.951 ms on 3.15. That is 5.79× and 5.64× faster than the checked Python implementation by sums of medians. It also beat the trusted Python implementation on all 50 streams in each runtime. One of those wins was under one percent. This comparison uses existing programs on one machine.

The entire gain cannot be attributed to tracking dependencies. Against a checked C memo that discards everything on a real change, tracking won 20 of the 22 streams on both versions. It avoided 265,377 calls to the underlying calculation. Some older programs benefited less. And the custom code using application knowledge was faster on every stream with such a comparison, including all 22 in the new group.

## Memory and release

The [allocation comparison](memory/RESULTS.md) found that a table for 8,192 possible questions and 4,096 inputs retained 1,352,088 traced bytes on CPython 3.13 after answering just 32 roots with borrowed values. The direct C memo retained 172,360 and Python retained 684,901. Calling clear reduced the masked engine to 33,176 bytes while keeping the current inputs. This measurement excludes untracked storage and uses a separate synthetic workload.

## Repeat the checks

Run these from this directory using Python 3.10+. The first command rebuilds reference answers, checks source fingerprints and verifies the timing records without native code. The second produces the report.

```sh
python3 -B trial.py --verify py313.json py315.json
python3 -B tables.py
```

For execution use GIL-enabled CPython, matching development headers and a local C11 compiler on macOS or Linux. The audit builds both native implementations in temporary storage. Replay checks the actual C outputs and computation counts against the same reference. The last command creates a fresh measurement in a new file.

```sh
python3 -I -B -S -bb trial.py --audit
python3 -I -B -S -bb trial.py --replay py313.json py315.json
PYTHONHASHSEED=280173 python3 -B trial.py --measure local.json
```

Build once and keep a loaded engine when using it across requests. A first load of a newly built binary on this host took as much as 228 ms. That single observation exceeds the 58 ms saved against trusted Python on the 22-stream group. The recordings include individual build and load times. The [example](masked/README.md) shows how to load a trusted local build.
