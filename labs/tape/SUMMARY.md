# Fast-forwarding a binary tape program

A small read/write automaton can spend most of its time doing the same local work. This interpreter records how the head leaves a group of cells. When the same input recurs it can apply the recorded writes, move the head and advance the clock in one operation. Each query supplies a rule table, an optional binary seed and a transition budget. The output includes the state, head, tape bounds and population. Small outputs can also include every final bit.

## Measured speed

On seven synthetic programs run twice each, the automatic engine took **11.788 ms** median for a batch of 48,002,038 simulated transitions. The native single-step loop took **254.602 ms**. That gives a **21.60×** wall-time speedup over a compiled baseline with direct rule indexing and one byte per tape cell. The same executable also ran two intermediate algorithms.

| Engine | Median ms | Range ms | Relative to single-step |
|---|---:|---:|---:|
| Single-step | 254.602 | 244.120–268.948 | 1.00× |
| Cached 12-cell blocks | 70.083 | 67.381–134.251 | 3.63× |
| Pairs and repeated words | 42.158 | 40.480–49.472 | 6.04× |
| Automatic | 11.788 | 8.139–12.789 | 21.60× |

Each of four trials started a fresh process per engine. The launch order rotated. The clock included Python input handling, process launch, simulation and summary parsing. Every timed endpoint was checked against an independent formula after timing. A separate untimed test checked full tapes through 4,096 transitions. The shared arm64 macOS machine used Python 3.15.3 and Apple Clang 21 with `-O3`. Building the 77,432-byte executable took 2.257 seconds in one measurement. Reuse the build for repeated calls.

## What made the difference

The left-moving writer repeats five symbols. A 12-cell block cuts that pattern at changing phases. Recording a complete sequence of forward exits over blank tape recovers the longer period. On the two writer runs this shortcut covered 7,999,680 of 8,000,000 transitions. The two irregular scans instead repeated complete configurations, so the engine could skip whole round trips even though their data varied from block to block.

The counter changes its high digits slowly while its low digits change constantly. A hierarchy of nested windows lets inner exits remain reusable when an outer digit changes. In a separate four-query counter batch totaling 32 million transitions, automatic took 10.227 ms median against 235.037 ms single-step, 96.752 ms for blocks and 20.618 ms for pairs. The four automatic trials ranged from 8.348 to 60.232 ms. Hardware load matters.

For growing or shrinking sweeps, the engine checks an induction over changing run lengths. It skips only copies for which the same branches and writes are justified. At a budget of 2⁶⁰, all six long-running examples matched independent endpoint formulas. The seventh stopped after 1,019 steps. This is a finite simulation check. There was no timed single-step run at that horizon.

## When it loses

The short prefix parity transform finished before startup costs could pay off. Over eight trials of 32 copies each, automatic was about 3.5% slower at 10.090 ms versus 9.748 ms single-step, with overlapping ranges. Programs with little reuse can also exhaust the work or storage limits. Requesting all output cells adds work proportional to their number. These speed ratios describe supplied workloads and budgets.

## Reproduce

From this directory with Python 3.10+ and GCC or Clang, run

```sh
python3 -B check.py
python3 -B -c 'from pathlib import Path; from tape import build; build(Path("build"))'
python3 -B bench.py --binary build/tape-native --steps 4000000 --batch 2 --trials 4
python3 -B bench.py --binary build/tape-native --steps 8000000 --batch 4 --trials 4 --case binary-increment
python3 -B bench.py --binary build/tape-native --steps 1000000 --batch 32 --trials 8 --case prefix-xor
python3 -B bench.py --binary build/tape-native --horizon 1152921504606846976
```

The [README](README.md) explains table syntax, cache validation, proof conditions, output fields and failure modes.
