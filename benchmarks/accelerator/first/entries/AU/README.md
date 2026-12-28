# Field subscriptions that expire on the first change

`run(score, post, k, payload)` handles a whole job with local state. Empty initial fields select a plain score. Otherwise each score receives a temporary field reader. Each frame applies its changes before answering. A zero rank limit returns every transformed score in request order. A positive limit returns positions, highest score first and earliest position first on ties.

## Paying for dependencies only on reads

The result table maps an item directly to its final integer. A dictionary miss runs both callbacks. During that score call, reading a field adds the item to a set for the field. Repeated reads share one entry. A changed field removes its whole set and deletes those items from the table. Nothing has to enumerate possible branches or build a list of fields for each item. An ordered lookup gathers duplicates and repairs missing results on demand.

For example, an item reads a selector and then the left field. Changing the selector removes its result. On demand the next calculation might read the right field instead. The left field can still contain an old subscription. Changing it may cause one unnecessary calculation. The new subscription to the right field still guarantees invalidation if that value changes.

This works because every live result has a subscription for every field that influenced it. Removing any of those subscriptions also removes the result. If all reads still agree, determinism forces the same branch choices, score and transformation. Recalculation always subscribes again, even when rounding gives the same output.

## Short jobs and ranks

Jobs under four frames bypass cross-frame indexing. So do watched jobs where each of three sampled change lists covers at least half the fields. For fresh rows of at least 32 items, a set detects when at most half the positions are distinct. In that case only distinct items are evaluated. The indexed route also drops its table after two successive high-miss gathers following the first frame. These choices affect cost only.

For repeated ranked rows with few removals, the first repair builds a membership set. Only removed items still present need evaluation. If every changed final score stays strictly below the previous last winning score, all winners and their order survive. A challenger reaching equality might win by position, so the shortcut includes equality among the reasons to reconsider. Full ranking uses a first maximum or a stable descending sort.

## Limits

With ordinary hash costs, each subscription removal can be charged to an earlier read. Space covers the fields, distinct cached items, outstanding subscriptions, temporary row data and returned tuples. In the worst case every item reads every field. Comparing rows and returning a fresh full tuple can require linear work. A full sort costs O(n log n) for n positions. Cheap callbacks with little repetition, many branch changes or widespread edits can favor direct evaluation. A short burst of misses can also disable reuse before a later stable phase.
