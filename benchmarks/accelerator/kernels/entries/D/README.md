# Maintaining stable top-k across uneven batches

Use `stream = kernel.make(score, post, initial, k, capacity)` and call `stream.apply(items, changes)` once per frame. With `initial=None`, the score takes a single integer. With a dictionary it also takes a field reader. Every replacement takes effect before evaluation. With `k=None` the answer contains every final value in order. Otherwise it contains the k best positions by descending final value, with earlier positions winning ties.

## Two cutoffs

A retained ranking keeps up to eight runners-up. It represents position i by the ordered pair `(-value, i)`. This works with arbitrary signed integers. Each pair is unique even when many positions have the same key or value.

* **Winning cutoff.** With identical requests and at most 16 invalidated keys, re-evaluate the affected active keys before expanding duplicates. If every changed final value stays strictly below the old kth score on both sides of the change, the same positions still win. The cached source values and dependencies advance. The ranking can keep its older baseline.
* **Reserve cutoff.** The next repair compares current final values to that baseline, including any deferred changes. Remove changed or deleted positions from the saved prefix. Admit changed or appended pairs at least as good as its old last pair. If the prefix contained the whole previous frame, admit all new pairs. Every omitted pair ranks behind the survivors. When at least k remain, taking their first k is exact. Trimming back to k plus eight preserves a leading slice for the next repair.

For example, with scores `(9, 8, 5, 1)` and k equal to two, raising the final score to seven leaves the answer unchanged. If the nine then falls to two, the previously deferred seven must win alongside the eight. Keeping the comparison baseline intact makes that change visible.

Repair stops probing after more than 24 changed positions or more than one twelfth of the new frame, including length changes. Dense changes or an exhausted reserve trigger fresh selection with a heap for narrow results and stable sorting otherwise. A single winner can use the first occurrence of the maximum.

## Alternating workloads

A batch whose distinct keys exceed capacity can use temporary copies of the caches. Nearly unique batches at least twice capacity use direct calls when their keys do not fit. This protects a recurring small batch from wholesale eviction. For oversized rankings with many duplicates and small k, the kernel sorts distinct keys by final value and accumulates occurrence counts to locate the kth score. It sorts fewer than k positions strictly above that score, then takes the earliest positions tied at it. No order from a large frame needs to persist.

A cached source records the fields actually read. A changed field invalidates its readers and removes their old dependencies. If none changed, deterministic evaluation follows the same branches. Recalculation records fresh dependencies even when the final value stays the same. The post cache is keyed by raw score and clears on overflow.

## Costs and checks

With n requests, comparing a full frame can still take O(n). Repairing d positions in a sorted list can shift O(dk) entries. Fresh selection takes up to O(n log n). For u distinct keys the multiplicity path takes O(n + u log u + k log k) under ordinary dictionary costs. These bounds exclude callback work and integer widths. Bypassing caches can lose reuse of expensive repeated post inputs.

Capacity C bounds each key cache and retained frame length. With F fields, storage is O(F + C) plus at most C times F dependency links indexed in both directions. Invalidation visits affected readers and their links. Temporary work can include an entire batch. Zero capacity retains only field state and fixed configuration.

Run `python3 -B check.py` with Python 3.10 or later. Assertions compare all replies with direct evaluation, including ties, changing reads, reserve exhaustion, delayed promotions and alternating batch sizes. They also check cache bounds, saved answers and unchanged inputs.
