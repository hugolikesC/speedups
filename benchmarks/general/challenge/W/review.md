# Challenging incremental panel updates

The observed-read index is useful for deterministic jobs whose dependencies change with the data. Its strongest competitor here is application structure. A read of a changed key does not imply that the whole job needs reevaluation.

* **Cart totals.** Index each product occurrence once. Retain a subtotal and a missing-line count per cart, so a price edit takes one arithmetic update per occurrence, even while a different item is unavailable.
* **Bus routes.** Register each visited stop, including missing stops, in a sparse dictionary of job positions. Consume that dictionary on an edit and register fresh routes while recomputing its jobs. Old subscriptions at other stops can cause extra work and occupy space until those stops change. A job's latest path always has a subscription at every read.
* **Layered images.** Fixed lists admit a static reverse index. This can overestimate dependencies behind opaque layers. When every pixel has the same front key and it occurs nowhere deeper, factor out that layer instead.

For front opacity a, exactly a units are consumed. Cache each tail's unrounded weighted sum and final coverage starting from 255 − a units. Only the front gray contribution changes at fixed opacity. Add it before rounding. Any edit to another key invalidates the tail cache. In the shared overlay workload, four possible opacities include full opacity, so at most three tail passes cover the panel while only the front changes. This is a structural bound, with no timing inference.

The specialization trades storage for reuse. Up to 256 opacity entries can accumulate per pixel during one call. Frequent edits behind a shared front invalidate that reuse and can make this path worse than sparse tracking. All methods still have to produce every ordered frame. The arithmetic and layer shortcuts require known job semantics, whereas recording reads transfers to other computations with the same table-access discipline.

Run `python3 -B check.py /path/to/trial.py` with the reviewed trial module. The checks compare nested types and values, then replay the panels in reverse test order to verify independence and retained results.
