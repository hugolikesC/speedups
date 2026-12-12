# When saving calls makes a batch slower

A dictionary can save a program from doing expensive work twice. Looking up each answer also takes work. In a batch where the first few calls are unusually expensive, an automatic policy can commit to a dictionary just as the remaining calls get cheap. These tests ask how much that decision can cost for two promising policies, E and F.

**On CPython 3.13.18, E took up to 261 times as long as the faster direct method. F took up to 53 times as long.** These are ratios of median batch times. All answers were correct in the tests. Both methods also delivered large gains on inputs with valuable repeats. We chose difficult examples after seeing the policies, so these numbers describe possible outcomes without estimating how often they occur.

## What happened

Each number below is a median in milliseconds. Direct uses the faster median of a list comprehension and Python's built-in map. Once is a fresh dictionary that evaluates each distinct key once. Adaptive is the public AdaptiveMap.

| Batch | Direct | Once | Adaptive | E | F |
|---|---:|---:|---:|---:|---:|
| Period of 257 | 5.783 | 1.011 | 1.043 | 0.972 | 0.620 |
| Repeated field | 6.286 | 0.712 | 0.823 | 0.684 | 0.343 |
| Expensive sorted key | 0.535 | 9.622 | 5.907 | 9.632 | 2.775 |
| Colliding runs | 0.197 | 65.087 | 65.987 | 1.328 | 10.353 |
| Distinct wide tail | 0.086 | 0.920 | 0.122 | 0.992 | 0.976 |
| Same shape with collisions | 0.083 | 21.443 | 0.154 | 21.672 | 2.498 |

A hash is a number Python uses to find a dictionary entry. Different integers can have the same hash. Correct lookup then needs more comparisons. In the last two rows, the first 16 inputs request the same costly square root. The next 1,536 distinct wide integers exceed a size limit, so the function rejects each with a quick bit-length check. In the final row, one third of these keys share a hash. E checks recent hashes for crowding. This pattern leaves enough other hashes to pass that check. E saved only 15 evaluations and paid for a growing number of comparisons.

The obvious full collision test hid the risk. For 768 distinct 1,024-bit inputs sharing one hash, E took 1.121 ms versus 1.096 ms direct. With only one third colliding, E took 2.543 ms. Increasing that batch fourfold raised E to 27.933 ms while the faster direct loop took 4.330 ms.

F can recognize a repeated sequence or a run of equal items. We expected that to help with periodic inputs. It did. With 16 field values across 4,096 records, both policies reduced the callback count to 16. F finished 18.3 times as fast as direct. But grouping can still leave a costly dictionary behind. On 384 consecutive runs of length 12 after the initial 16 items, F cut the count from 4,624 to 385. With all 384 run keys sharing a hash, its time rose from 0.374 to 10.353 ms.

The sorted-key example needs no unusual hashes. The function takes the integer square root of a row sum. Sorting each row produces a valid way to identify permutations. Once the rows grew, sorting cost more than simply adding the numbers. All 896 keys were distinct. A separate allocation trace peaked near 1.31 MiB for E versus 14 KiB for the comprehension. Tracing can change decisions, so these peaks come from separate calls.

## How to use the findings

Prefer direct execution when calls are cheap or keys are costly. Measure reuse when repeats save substantial work. A short pilot cannot certify later costs. Any proposed default should face both changing workloads and ordinary one-pass reuse.

We ran 17 synthetic cases on a shared arm64 Mac, with two warmups and 12 balanced timings per method. Each timing includes setup, decisions and producing the answer list. A second run on CPython 3.15.3 repeated the key regressions at 279 times for E and 60 times for F. The last two cases were added after an initial smoke test.

Run `python3 -B check.py` and `python3 -B bench.py --quick` here. The [README](README.md) links all measurements, methods and checks.