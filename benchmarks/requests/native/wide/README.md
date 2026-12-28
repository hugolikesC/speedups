# Wider queries with changing dependencies

The [development comparison](CHOICE.md) selected D for the next round. See the [original design](PLAN.md), [driver](wide.py), [source fingerprints](sources.json) and [updated protocol](RESUMPTION.md). The original wide applications were exposed when the project paused, before selection. Their results are diagnostics on known data. Three [additional applications](sealed/README.md) with two seeds each stayed separate through selection.

The [results](RESULTS.md) show that D failed to improve overall time on the six new streams. B finished ahead of the released engine in all six on both versions, an exploratory finding. D reduced [resident memory](resident/RESULTS.md) when the working set was sparse. See the [short report](SUMMARY.md) for how to interpret these differences.

The [completed trial](../RESULTS.md) covers different, already known inputs. The [released engine](../../../../docs/fastqueries.md) continues to use the original [Masked implementation](../masked/README.md). The candidates here remain experimental.

## What the code tests

When several input indices share a bit in a dependency mask, an unrelated edit can trigger a fresh calculation. A dense answer table can also cost memory for questions nobody asks. The four designs address different parts of that problem.

| Design | Approach |
|---|---|
| [A](A/README.md) | Grouped masks combining column and page information |
| [B](B/README.md) | Short read lists and packed blocks |
| [D](D/README.md) | Allocate storage as questions arrive |
| [E](E/README.md) | Exact invalidation of affected answers |

The [work analyzer](C/README.md) counts calls. The [reference evaluator](F/README.md) checks complete replies. The [audit](G/README.md) includes invalid inputs and callback lifetimes. The [allocation measurements](memory/RESULTS.md) include both sparse and fully occupied caches.

## Inputs

The [source review pane](H/README.md) uses the pinned text of 15 public files. The other applications cover a [print manual](I/README.md), [asset builds](J/README.md), [supplier prices](K/README.md), [bike availability](L/README.md), [music arrangements](M/README.md), [meeting rooms](N/README.md), [kit inventory](O/README.md), [transit](P/README.md), [rain gauges](Q/README.md), [handbooks](R/README.md) and [stencil previews](S/README.md).

Each folder contains its own check. The [build helper](native.py) requires a trusted local C11 toolchain and regular GIL-enabled CPython with matching headers. Use the archived development records and choice file to reproduce the selection.
