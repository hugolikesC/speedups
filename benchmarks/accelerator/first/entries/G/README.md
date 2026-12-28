# Direct evaluation with selective reuse

`run(score, post, k, payload)` consumes one job in order. It imports nothing, runs no training calls and keeps no state after returning the replies. A single frame with fewer than 12 items goes straight through both callbacks. With `k = 0` the reply contains every final value. Positive k requests positions, including separate positions for duplicate inputs.

## When to build a table

The same rule applies to source items and intermediate scores. A complete lookup hit returns the ordered answers immediately. After a miss, uniform batches can use one evaluation. Small batches otherwise take the direct path.

For a large batch without a table, an equal first and middle key suggests repetition. Otherwise the selector checks up to eight adjacent keys and forty spaced keys. If all sampled keys differ, it goes direct. The sample uses integers already available at that stage. It never calls either callback.

When the selector counts distinct keys, it builds or extends a table only if at most three quarters as many evaluations as positions are needed. Each missing key is evaluated once, and exact lookup restores all positions. For example, a first frame of 128 alternating copies of two keys needs two score calls and two post calls. A direct pass can also seed a table if the next batch appears to reorder its items.

## Field changes and ranking

A watched job keeps one dictionary of field values actually read since the last invalidation. Each score call receives a temporary bound lookup. If no recorded field changes, determinism preserves every read, including branch choices. Newly requested fields come from the current state. A changed recorded field invalidates all source answers, even on an empty frame. When the identical request has an exact grouping, every value can be replaced while keeping its keys. Post results depend only on the intermediate integer.

An unchanged valid frame can replay its answer. An identical vector of final values can reuse a ranking even after edits. For a small shortlist in a large frame, the algorithm stably sorts a prefix of about `sqrt(n*k)` positions. Its kth score rules out all later scores at or below it. Earlier positions win ties. Sorting the surviving candidates therefore gives the exact full-sort winners.

## Costs and limits

With ordinary dictionary costs, mapping requires linear work in input positions, changes and field reads, plus the callback costs. Ranking can still cost `O(n log n)` per frame. Tables can grow with distinct inputs and scores within one job. Fields, frame-sized temporary storage, integer sizes and retained replies also matter.

Sampling can miss separated repeats. A late miss can discard a nearly complete lookup pass. One frequently changed field can invalidate unrelated answers. If all large scores arrive late, prefix pruning may add work. Cheap functions can favor a direct loop.

Run `python3 -B -bb check.py` for hand cases and seeded differential checks against fresh evaluation and full sorting.
