# Recovering repeated reports across different target quantities

The split index compiles short rules into changes and evaluates longer rules on demand. Without long rules, the number of changes through the current position identifies the complete report. One long rule can make that key unsafe. The checkpoint path then uses the exact position as its key. For whole-carton orders this can force a fresh scan and a new group vector for each of many positions with identical answers.

## A depot that has no stock rows

The stress case uses 32 active depots. Each has one open-carton row with two purchase thresholds and five larger rows with 80 thresholds each. The 192 requested target quantities cover 961 through 1,152, first in order and then in interleaved runs across eight bands. Every quantity is distinct.

With 32 groups the implementation uses packed arithmetic. Append one empty depot to the report and the group count crosses the packed limit. Nothing changes in the first 32 totals. The 33-group case admits 64 events from the short rows and leaves 160 rows outside the index because their 80 thresholds exceed the per-row allowance of 64. All 192 positions miss the exact-position memo. This requires 30,720 residual row visits and 6,336 slots in returned report tuples, in addition to setup, searches, checkpoint copies and replay. Those counts follow from the control flow.

## A narrower memo key

Consider only the long rows. Let `o` be the first stock level among them and `d` the greatest common divisor of their pack sizes and their stock differences from `o`. Every possible long-row change is at a position of the form

```
stock + 1 + j * pack = o + 1 + t * d
```

A shelf limit can remove later changes but cannot move them. Therefore `(x - o - 1) // d` is a sufficient key for the long rows. Pair it with the number of short-row events at or below x. Equal pairs imply equal contributions from both parts. Using an upper bound includes all tied events at once. The proof holds across backward seeks and requires no knowledge of later positions.

Here the long rows share a spacing of 24. The short rows have stock levels offset by 11, making the common spacing across *all* rows one. Each band of 24 quantities splits into 11 and 13 at a short-row cut. The long rows change at the band boundaries. The grid alone would merge positions 961 and 972, while the short-row rank alone would merge 984 and 985. Both merges would be wrong.

The demonstration treats up to two thresholds as short. That gives the same split as the checkpoint method on the 33-depot example. It computes the spacing during a pass over the rows, collects and sorts short cuts, and uses one binary search, a grid division and dictionary probes per request. It recomputes a complete report from scratch on each new pair. An implementation with checkpoints could retain its existing reconstruction on a miss. The same key works for a media planner combining channel fees at irregular cue points with charges for whole blocks of samples on a shared grid.

## Limits

Moving one long row's stock by a single unit reduces the spacing to one. The grid then gives no reuse across distinct positions. An implementation can stop updating the divisor once it reaches one and keep its original position key. A batch with few repeated pairs can lose to simpler processing after paying for the extra arithmetic and tuple keys. Large integers also increase division and dictionary costs.

## Verification

Run `python3 -B audit.py trial.py improved.py` with the two reviewed, trusted source files. The audit compared the direct and split methods against independent calculations for 1,025 batches and 19,064 positions per method. It checked exact nested types and group order, then revisited all 2,050 saved batches. The grid demonstration also agreed on all 240 restocking batches.

The cases include small exhaustive pack combinations, scaled coordinates with a 75-bit shift, aggregate costs just below and at the 32-bit boundary, very large line caps, price thresholds that collapse onto one order quantity and tied power changes. The depot test also checks that appending the unused group appends exactly one zero, even when requests are interleaved.

| Depot case | Positions | Grid keys | Distinct reports | Rows scanned on grid misses |
| --- | --- | --- | --- | --- |
| 32 active | 192 | 16 | 16 | 3,072 |
| One extra empty | 192 | 16 | 16 | 3,072 |
| Extra empty with seeks | 192 | 16 | 16 | 3,072 |
| One stock shifted by one | 192 | 192 | 18 | 36,864 |

The table counts work in the demonstration. It excludes its setup and key calculations. With the existing checkpoints, 16 misses would require 2,560 residual visits and 528 tuple slots for complete reports, plus checkpoint construction, replay and the outer answer references. These counts do not establish a runtime gain or prove correctness on all inputs.
