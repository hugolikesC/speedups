# Reusing decisions across disjoint integer ranges

Call `fn = policy.make(solve)` once for a fixed dataset and pass each integer setting to `fn` in arrival order. Discard the evaluator when the dataset changes. The solver must be deterministic and free of side effects. Its only use of the setting is through the six ordinary comparisons with exact Python integers on either side. Later thresholds can depend on earlier decisions. The setting ranges from zero through 2⁶³ − 1. Results must be immutable and independent of the setting except through those decisions.

A queue planner illustrates the benefit. A forecast selects the number of staffed lanes. The planner then assigns 80 pending jobs to the next free lane. Forecasts 129 and 220 both open two lanes. Once the first schedule has been calculated, its comparisons certify every forecast from 129 through 256. The entire assignment can be reused for 220 even on its first appearance.

## Inferring the valid set

On a miss the evaluator normally passes a comparison proxy to the original solver. It starts with the full inclusive domain. A true `x < b` lowers the upper endpoint to at most `b - 1`. A false result raises the lower endpoint to at least `b`. The inclusive comparison uses `b` and `b + 1` respectively. Complementing these tests handles the other two inequalities. Python reflects reversed operands. Bounds outside the domain cannot expand it.

An observed match pins the setting to one point. A failed equality or a true `x != b` excludes one point. An excluded endpoint can be trimmed immediately. Up to 128 interior exclusions are recorded, so rejecting days 3 and 11 can certify the ranges before, between and after those days with a single solver call. Once the exclusion set is full, another distinct interior exclusion keeps the side containing the query. This extra comparison conservatively narrows reuse. Sorting the retained exclusions and cutting the final interval produces at most 129 nonempty spans. With no comparisons, the whole domain remains valid.

For any point in the final set, every observed comparison has the same truth value. Inductively, identical earlier outcomes imply the same next comparison and bound. The extra side decisions also hold on the retained set. Thus a probe at any covered point would follow the same path, make the same updates and produce the same set and reply. Two such sets that intersect must be identical. A miss is outside all resident sets, so its new spans are disjoint from every stored span. Whole records are always removed together. This argument needs neither monotonicity nor equality tests on replies.

## Lookup, storage and costs

The last span is checked first. Otherwise binary search finds the greatest lower endpoint at most equal to the query. Disjointness leaves only that span to check against its upper endpoint. With S spans this takes O(log(S + 1)) search work. The last span takes constant work on a hit.

Each fresh evaluator starts empty. It stores at most 128 answer records and 256 spans. Each span refers to its owner, and the owner stores one reply. The two eviction queues use record identity. A first hit promotes a record to a protected queue of up to 96 recently reused records. Excess records return to the ordinary queue. Pressure evicts the oldest ordinary record first, then protected records if necessary.

After 128 consecutive probes with equal endpoints and no hit, the next seven misses run directly on integers without admission. This keeps existing records searchable during a scan. A hit resets the streak, while an already scheduled group of direct calls finishes on misses. If the streak continues, every eighth miss probes again. These thresholds are heuristics.

Each miss pays for one solver execution. Probing also dispatches its comparisons and sorts up to 128 excluded integers. Inserting or retiring a span can shift O(S) list entries. A fragmented record can evict several others. Releasing an evaluator drops both queues, the index and all held replies. Metadata is bounded independently of stream length. Reply sizes, integer operations, solver work and object release costs still matter.

## Checks and limits

Run `python3 -B check.py` beside the implementation. The script compares typed answers with direct calls, saves replies across eviction and release, and checks storage invariants on selected traces. It exercises both operand orders, extreme thresholds, random dependent branches, two interleaved instances and opaque unhashable replies. The counts below include all solver calls, including uncached ones. They measure evaluations only.

| Stream | Distinct settings | Direct calls | Policy calls |
| --- | ---: | ---: | ---: |
| Shuffled queue forecasts | 2,048 | 2,048 | 16 |
| Calendar with 64 exceptional days | 512 | 512 | 65 |
| Fragmented calendars | 1,536 | 1,540 | 944 |
| Cheap distinct settings | 512 | 512 | 512 |
| Three passes over 129 singleton ranges | 129 | 387 | 131 |
| Three passes over 129 two-point ranges | 258 | 387 | 387 |
| New repeated value after a scan | 129 | 144 | 136 |

The calendar shares one answer across 65 separated spans. The two-point cycle evicts each record just before reuse. The change after a scan makes seven direct calls before the new value is admitted. Cheap decisions with little reuse can cost more once inference and maintenance are included. These examples establish no elapsed-time advantage.
