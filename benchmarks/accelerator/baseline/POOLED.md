# How long would the whole mix take to repay setup?

This secondary calculation uses the [published measurements](RESULTS.md). The [registered plan](PLAN.md) gives each application its own comparison. Here one cycle runs all four jobs for each application in a section. Repeating that mix is a projection. We did not time hundreds of cycles.

H calls the existing function. O uses the original planner. B gives the planner that same function as its reference. OB and BO reverse the training order on the same jobs. The rows share inputs and one machine.

The first three times sum job medians **after setup**. B wins counts jobs where B took less time than H. Savings divide the time saved by the time of the named comparator. B setup includes binding, preparing training inputs and tuning once for each application. H has no setup charge.

## Portable Python

| Python | Order | Jobs | H ms | O ms | B ms | B wins | Saved vs H | Saved vs O | B setup ms | Cycles | With build and load |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | OB | 20 | 3.51096 | 5.03575 | 3.23631 | 6 | 7.82% | 35.73% | 170.35971 | ≥621 | ≥621 |
| 3.13.18 | BO | 20 | 3.51315 | 5.02844 | 3.23639 | 3 | 7.88% | 35.64% | 169.72929 | ≥614 | ≥614 |
| 3.15.3 | OB | 20 | 3.48913 | 4.43675 | 3.18883 | 3 | 8.61% | 28.13% | 158.90862 | ≥530 | ≥530 |
| 3.15.3 | BO | 20 | 3.51971 | 4.61879 | 3.21681 | 5 | 8.61% | 30.35% | 158.79429 | ≥525 | ≥525 |

## Native integer subset

| Python | Order | Jobs | H ms | O ms | B ms | B wins | Saved vs H | Saved vs O | B setup ms | Cycles | With build and load |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 3.13.18 | OB | 12 | 2.12027 | 2.53383 | 1.82406 | 6 | 13.97% | 28.01% | 93.20100 | ≥315 | ≥1169 |
| 3.13.18 | BO | 12 | 2.08942 | 2.52110 | 1.80950 | 4 | 13.40% | 28.23% | 93.93329 | ≥336 | ≥1239 |
| 3.15.3 | OB | 12 | 1.96538 | 2.14165 | 1.62069 | 7 | 17.54% | 24.33% | 87.33142 | ≥254 | ≥992 |
| 3.15.3 | BO | 12 | 1.96594 | 2.14058 | 1.61994 | 6 | 17.60% | 24.32% | 87.32546 | ≥253 | ≥989 |

Cycles gives the minimum repetitions for B to match or beat H, assuming unchanged costs. Divide B setup by the difference H − B per cycle and round up using unrounded medians. The last column includes one shared native build and load where applicable. Neither column includes interpreter startup. A single application can still lose forever. See the [individual comparisons](RESULTS.md) before deciding what to run.

Recreate this page with `python3 -I -B -S pooled.py` in this directory.
