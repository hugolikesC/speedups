# When jumping across a pipeline loses to a single scan

**This is a niche optimization.** Changing the archive's growth rate from constant to linear erased every rule saving in the affine evaluator. Exact quadratic jumps reduced 2,048 state updates to 210 in one history. Counting run discovery alongside threshold tests gave 2,542 comparisons against 2,024 for a specialized scan. No elapsed times were measured.

## Reproduce

Run `python3 -B independent.py` with Python 3.10 or later. To also check the original graph evaluator, supply its file as in `python3 -B independent.py path/to/experiment.py --details`. The comparison imports that implementation unchanged. The standalone run includes the scan, quadratic jumps, independent replay and edge tests.

For one plan with quota 32 and rate 2, requested twice, the result contains the final balance and active count, the two sums and the flags in tick order.

```python
from independent import report

reply, work = report((1,)*64, 0, (32,), (2,), (0, 0))
assert reply == ((64, 32), (2080, 1056), ((0, 0),)*32 + ((1, 1),)*32)
assert work.jumps == 2
```

## A new application

A build archive starts at one million blocks. Each integer change updates its balance. A report compares 16 storage plans at once. Each plan counts ticks strictly above its quota and charges a positive rate times the excess at each tick. The archive reports its final balance and the sum of post-update balances. Every tick also returns 18 flags in a shuffled plan order with two repeated columns.

Each history has 2,048 changes. Steps alternates constant additions and removals. Curves ramps the change linearly from growth to deletion in each of four cycles. Rapid packs many quotas inside the range of 32-tick cycles. Noise shuffles the changes from curves, preserving the multiset. Seeds 137 and 991 generate quotas, rates, projections and cycle scales where applicable.

The graph adds 17 rule records and 18 output IDs to the shared input. One integrator feeds 16 plan stages. Direct and fixed modes each made 34,816 ordinary rule calls in every history. Each memo run made 34,816 lookups across 17 fresh tables capped at 256 entries each. Curves with seed 137 required 30,736 inserts on misses, 26,384 evictions and 4,352 entries to clear.

| History | Memo misses, 137 / 991 | Affine ordinary + probe, 137 | Affine ordinary + probe, 991 |
| --- | ---: | ---: | ---: |
| Steps | 27,199 / 27,846 | 241 + 227 | 238 + 223 |
| Curves | 30,736 / 30,481 | 34,816 + 122 | 34,816 + 122 |
| Rapid | 27,823 / 28,012 | 34,816 + 117 | 34,816 + 117 |
| Noise | 34,198 / 34,098 | 34,816 + 0 | 34,816 + 0 |

The original jump mode samples 48 extra items and reads the 2,048 changes. Noise is declined. Admitted histories require 35 dependency and output references. On steps, seed 137, the probes constructed 763 affine values and traced 219 comparisons, with 112 crossing divisions. Curves produces a quadratic balance that fails the affine state test. Its first stage fragments, live storage reaches 1,028 spans and the remaining 32,768 stage visits run densely. Every graph method delivers 36,864 ordered flag cells.

## Fusing the report

The competing `bucket` scan takes the same sorted quotas, allowing ties. For balance `y`, let `k` count quotas strictly below it. Only indices less than `k` are active. Check the boundary in the direction of motion, try the adjacent band, then binary search the remaining side if needed. Accumulate balances locally and post a duration and sum only on a band change or at the end.

A reverse pass over bands above quota index `i` gives active duration `Q` and balance sum `S`. Its charge is exactly `rate[i] * (S - quota[i]*Q)`. This removes the per-plan tick loop even on irregular input. Both specialized methods initialize three arrays of 17 slots, sum 17 band totals and fold 16 quotas. Each post performs two histogram additions and a row cache lookup. A new band creates one immutable tuple of 18 flags on first use. Both methods write 2,048 row references to a list and copy them into a tuple. There are at most 306 physical flag slots in these templates. No table survives the call.

## Extending the jump

Find runs of changes `x, x+d, ...` while scanning the source. From balance `s`, the new balance and its accumulated sum over the next `h` ticks are

```
V(h) = s + h*x + d*h*(h-1)/2
A(h) = h*s + x*h*(h+1)/2 + d*(h-1)*h*(h+1)/6
```

Summing the changes gives the first identity. Summing that identity gives the second. Split at each sign reversal of the changes before using endpoints. For example, 32 changes starting at 32 with step −2 give first and last balances of 32 from zero. The eighth is 200. A quota of 224 is exceeded on 14 interior ticks.

Within one monotone piece, locate the first balance's band. Try tick eight and then the far endpoint. A failed eight-tick test sends eight ticks through ordinary processing. If the far endpoint exceeds the band, find the last valid tick exactly. Orient the motion upward by negating both coefficients on descent. The distance budget is upper quota minus starting balance on ascent, or starting balance minus lower quota minus one on descent. The one preserves strict inequality. An open end in the direction of motion permits the full jump.

Solve `d*h² + (2*x-d)*h <= 2*budget` on the increasing branch of displacement. A linear crossing needs one division. For positive curvature use the floor square root of the discriminant. For negative curvature the subtracted root needs a ceiling, exactly `1 + isqrt(discriminant - 1)`. The failing far endpoint ensures the discriminant is positive in that case. Use `V` and `A` to advance and resume at the next unprocessed tick. No floating point or approximate crossing test is involved.

| Seed | History | Band comparisons, scan / auto | Balance and sum updates, scan / auto | Slope tests | Roots | Posts, both | Templates, both |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137 | Steps | 2,108 / 423 | 2,048 / 148 | 2,039 | 0 | 97 | 17 |
| 137 | Curves | 2,024 / 477 | 2,048 / 210 | 2,043 | 79 | 96 | 17 |
| 137 | Rapid | 5,182 / 5,190 | 2,048 / 2,048 | 62 | 0 | 1,280 | 11 |
| 137 | Noise | 1,680 / 1,680 | 2,048 / 2,048 | 0 | 0 | 77 | 3 |
| 991 | Steps | 2,121 / 506 | 2,048 / 257 | 2,039 | 0 | 95 | 17 |
| 991 | Curves | 2,106 / 554 | 2,048 / 306 | 2,043 | 66 | 95 | 17 |
| 991 | Rapid | 4,926 / 4,934 | 2,048 / 2,048 | 62 | 0 | 1,408 | 12 |
| 991 | Noise | 1,386 / 1,386 | 2,048 / 2,048 | 0 | 0 | 115 | 2 |

Band comparisons include forecasts. Template creation separately costs 18 index comparisons per template in both versions. Each update advances the balance and running sum once. Steps uses 91 and 71 linear crossing divisions even though it needs no square roots. Graph calls, updates and comparisons are distinct units.

Automatic mode reads 24 extra items and makes 22 bend tests, declining at six bends. It declines shorter inputs too. The table's slope tests cover subsequent run discovery. On curves, seed 137, it also sets four initial slopes, divides at four turns, makes 177 forecasts and inverts 79 crossings. It saves 1,838 updates and 1,547 band comparisons. Those savings have to pay for discovery, 83 multi-tick advances, boundary arithmetic and loop overhead. Adding slope and bend tests takes these comparisons to 2,542 against the scan's 2,024. These counts exclude loop control, sign tests, indexing and allocations. Operand widths also matter.

Rapid defeats the jump. After at least 64 ticks without a jump the automatic method returns to the scan at a monotone boundary. Here it resumes for 1,984 ticks, reads one lookahead twice and wastes eight forecasts. Forcing progressions wastes 256 forecasts and 1,983 slope tests. A noisy prefix can also hide valuable runs. Twelve alternating pairs of +1 and −1 followed by 2,024 ones take 26 updates in forced mode and 2,048 in automatic mode. Every exact method must inspect each arbitrary input change because changing one unread value changes the final balance.

## A general scheduler correction and its limit

Repeating a requested output can accidentally change the execution of unrelated stages. The original evaluator treats repeated output IDs as multiple consumers when deciding whether a fragmented early column should switch the rest of the graph to dense execution.

Try 32 independent stages over 2,048 ones. The first toggles between 1 and 0. The others add the input to their state. Request all 32 outputs followed by the first again. The extra copy triggers the switch. `share_sinks` indexes the 33 IDs, evaluates 32 distinct columns and restores the exact projection. It needs a 33-entry gather map, 65,536 temporary cells and 67,584 final cells. Its call count matches forced execution in all three examples below.

An alternative, `choose`, avoids the second output materialization. It scans the requested IDs and graph links, ignoring repeated projections for the decision only. It only considers overriding the default if a duplicate early output could trigger the switch and no early column has multiple uses after deduplication. It then tests three ticks on unique outputs. If fewer than half bend, it selects the original forced mode with all requested outputs. Both modes retain the original pure integer rule contract. Setup indexes 33 IDs, compares their early counts with those of 32 unique IDs and checks 32 parent links. The pilot reads three changes, calls 96 rules, creates 96 cells and tests 32 second differences. The full execution starts fresh.

| Stages | Original calls | Memo misses | Compact calls | Chosen calls including pilot | Peak spans original / compact |
| --- | ---: | ---: | ---: | ---: | ---: |
| One oscillator | 65,658 | 63,490 | 2,232 | 2,328 | 1,025 / 1,056 |
| All oscillate | 65,658 | 64 | 69,440 | 65,754 | 1,025 / 32,769 |
| All oscillate after three zeros | 65,656 | 96 | 69,376 | 69,472 | 1,026 / 32,770 |

In the first case, 65,536 ordinary calls plus 122 probes became 2,079 ordinary calls, 153 probes and 96 pilot calls. Memoization exploited the short cycles in the last two cases. Each memo run paid for 65,536 lookups and cleared 7,938, 64 or 96 entries respectively.

The final case fools the pilot. Forced mode also bypasses the original source admission check. Keep the default under tight memory limits. A production scheduler could separately count output references for reclamation and distinct consumers for scheduling, with a live storage limit even on graphs with no shared dependencies.

## Checks and limits

The checks compare full ordered rows, all final states and charges, then revisit saved replies after later runs. They count source accesses independently and reconstruct expected band posts and templates. They include all 364 ternary histories through length five, 875 affine histories, 252 crossing tests near ties with integers up to 61 digits, 48 mixed histories and 40 output orders of length zero through three.

The scan and quadratic method require exact integer increments, a common balance, ordered fixed quotas and linear excess charges. They cannot replace arbitrary graph rules. The scheduler choice applies to the broader graph interface, where probes can be much more costly than ordinary calls. The ideas draw on cumulative histograms, arithmetic progressions, discrete event simulation and projection sharing. No novelty or universal performance claim is implied.
