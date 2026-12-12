# Fixed selection for the new specialist comparison

We selected [Combined](combined/README.md) on CPython 3.13.18. We will use the same source on the 44 new streams in both Python versions. This decision used only the [44 earlier streams](../RESULTS.md). The first study's test examples serve as development data here. The [plan](PLAN.md) fixes the criterion and [choice.json](choice.json) records the source fingerprint.

| Checked implementation | Sum of whole-stream medians in ms |
|---|---:|
| [Original](../native/README.md) | 11.365 |
| [Direct safe ASCII](ascii/README.md) | 9.391 |
| [Integer changes](digits/README.md) | 9.983 |
| [String method dispatch](A/README.md) | 11.161 |
| [Ordering labels](B/README.md) | 11.193 |
| [Reusing repeated strings](E/README.md) | 11.782 |
| [ASCII and integers together](combined/README.md) | **7.910** |

The application-specific methods took 17.996 ms in the same [development run](development.json). Combined beat the original in 41 of 44 streams and the specialists in 40. Its first reply, including construction with the extension already loaded, was also faster than the specialist in all 44. No inference about the fresh streams follows from the development wins.

The algorithms passed the [rejection tests](../audit/README.md), [interrupted-update checks](G/README.md) and complete output comparison before selection. See the [driver](select_rows.py) and [method hashes](sources.json). Build and loading time are recorded separately. The [additional comparison with external libraries](../libraries/PLAN.md) has no role in selection.
