# Wider queries — source snapshot

**Status: paused before timing and selection.** This folder preserves the [study design](PLAN.md), the [driver](wide.py), [source fingerprints](sources.json) and the unmeasured applications together. No method qualified on the 50 earlier streams in this study because the selection round was never run. There are no measurements of transfer to these new applications. They are public now, so any later comparison must disclose their prior availability.

The [completed trial](../RESULTS.md) covers different, already known inputs. The [released engine](../../../../docs/fastqueries.md) continues to use the original [Masked implementation](../masked/README.md). No new performance claim or package change follows from this snapshot.

## What the code tests

When several input indices share a bit in a dependency mask, an unrelated edit can trigger a fresh calculation. A dense answer table can also cost memory for questions nobody asks. The four designs address different parts of that problem.

| Design | Approach |
|---|---|
| [A](A/README.md) | Grouped masks combining column and page information |
| [B](B/README.md) | Short read lists and packed blocks |
| [D](D/README.md) | Allocate storage as questions arrive |
| [E](E/README.md) | Exact invalidation of affected answers |

The [work analyzer](C/README.md) counts calls. The [reference evaluator](F/README.md) checks complete replies. The [audit](G/README.md) includes invalid inputs and callback lifetimes. The [memory protocol](memory/PLAN.md) specifies a separate experiment. Its driver is included without a full allocation record.

## Inputs

The [source review pane](H/README.md) uses the pinned text of 15 public files. The other applications cover a [print manual](I/README.md), [asset builds](J/README.md), [supplier prices](K/README.md), [bike availability](L/README.md), [music arrangements](M/README.md), [meeting rooms](N/README.md), [kit inventory](O/README.md), [transit](P/README.md), [rain gauges](Q/README.md), [handbooks](R/README.md) and [stencil previews](S/README.md).

Each folder contains its own check. The [build helper](native.py) requires a trusted local C11 toolchain and regular GIL-enabled CPython with matching headers. The timing and replay paths in the driver expect development and choice files which are absent from this snapshot.
