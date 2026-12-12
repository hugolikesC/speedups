# Fast-forwarding a binary tape program

This interpreter records how a read/write head leaves a group of binary cells. When the same input recurs, it can replay the writes, move the head and advance the clock in one operation. Supply a rule table, an optional seed and a step budget. The result includes the state, head, tape bounds and count of ones. Small outputs can include every final bit.

## Measured speed

On seven synthetic programs run twice each, the automatic engine took **11.788 ms** median for a batch of 48,002,038 simulated transitions. The native single-step loop took **254.602 ms**. That gives a **21.60×** wall-time speedup over a compiled baseline with direct rule indexing and one byte per tape cell. A separate rerun measured 11.839 ms versus 231.157 ms, or 19.53×.

| Engine | Median ms | Range ms | Relative to single-step |
|---|---:|---:|---:|
| Single-step | 254.602 | 244.120–268.948 | 1.00× |
| Cached 12-cell blocks | 70.083 | 67.381–134.251 | 3.63× |
| Pairs and repeated words | 42.158 | 40.480–49.472 | 6.04× |
| Automatic | 11.788 | 8.139–12.789 | 21.60× |

Four trials used fresh processes in rotating order. Within a batch, a cached exit could help a later query. The clock included Python input handling, process launch, simulation and summary parsing. Every timed summary was checked against an independent formula after timing. An untimed check compared each full tape at a budget of 4,096 steps. The shared arm64 macOS machine used Python 3.15.3 and Apple Clang 21 with `-O3`. Building the 77,432-byte executable took 2.257 seconds in one measurement. Reuse this native build.

## What made the difference

The left-moving writer repeats five symbols. Its phase changes across 12-cell blocks. Recording a complete sequence of forward exits over blank tape recovers the longer period. On the two writer runs this shortcut covered 7,999,680 of 8,000,000 transitions. The two irregular scans instead repeated complete configurations, so the engine could skip whole round trips even though their data varied from block to block.

The counter changes its high digits slowly while its low digits change constantly. A hierarchy of nested windows lets inner exits remain reusable when an outer digit changes. In a separate four-query counter batch totaling 32 million transitions, automatic took 10.227 ms median against 235.037 ms single-step, 96.752 ms for blocks and 20.618 ms for pairs. The four automatic trials ranged from 8.348 to 60.232 ms. A rerun gave 10.429 ms versus 200.462 ms single-step.

For changing sweep lengths, the engine verifies an induction over word counts. It skips only copies for which the same branches and writes are justified. At a budget of 2⁶⁰, all six long-running summaries matched independent formulas. The seventh stopped after 1,019 steps. This is a finite simulation check. There was no timed single-step run at that horizon.

## When it loses

The prefix parity transform needed 1,019 steps per input. Timings include the process launch. Over eight trials of 32 copies each, automatic was about 3.5% slower at 10.090 ms versus 9.748 ms single-step, with overlapping ranges. Programs with little reuse can also exhaust the work or storage limits. Requesting all output cells adds work proportional to their number. These speed ratios describe supplied workloads and budgets.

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

See [usage and limits](README.md) and [independent speed comparisons](CHALLENGE.md).