# Locked selection for nested requests

We selected [F](F/README.md) on CPython 3.13.18 before opening the six test families. Its [sum of whole-stream medians](choice.json) was 63.899 ms, the lowest among the six candidates. F records which inputs each answer used in a bit mask. A question inherits the masks of questions it asks. A collision can trigger extra work. Read the method notes for the fallback when changes are frequent.

| Method | A | B | C | D | E | F | Memo | Slots |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ms | 151.675 | 129.430 | 80.763 | 80.477 | 97.023 | 63.899 | 97.941 | 83.350 |

These are [development observations](development.json) on ten streams in five families. The two direct methods are reference points. Neither is eligible for selection. F won nine streams against the faster of the two direct methods per stream and was the fastest candidate on four. Other streams may favor a different policy.

All eight methods passed the initial [conditional checks](G/README.md) and a [separate review](verification/README.md) of 4,008 frames and 16,482 answers on CPython 3.10, 3.13 and 3.15. These checks cover changes of branch and long gaps with no requests. They cannot prove correctness for an arbitrary callback.

See the [plan](PLAN.md), [source fingerprints](sources.json) and [comparison](compare.py). The same choice applies to both test interpreters.
