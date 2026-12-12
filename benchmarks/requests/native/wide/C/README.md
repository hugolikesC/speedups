# What do mask collisions cost?

`analysis.describe(sample)` reports integer work counts for three caches and a fresh per-frame memo. It executes the supplied Python function independently under each policy, checks every ordered output and every visited question against fresh evaluation, and compares both scalar types and values. The counts describe callback work. They do not predict elapsed time.

Run `python3 -B -bb check.py` with Python 3.10+. No extension or external data is needed.

```python
from analysis import describe

def compute(q, read, ask):
    return read(0) if q == 0 else ask(0)

frames = [({}, (1,)), ({1024: 1}, ()), ({}, (1, 1))]
s = describe(((0,) * 1025, 2, compute, frames))
assert s["exact_calls"] == s["mixed_calls"] == 2
assert s["direct_calls"] == s["modulo_calls"] == 4
assert s["modulo_extra_nested"] == 1
```

Writing slot 1024 during an empty request invalidates both modulo entries through the bit shared with slot 0. The next request reruns the parent and its child. The duplicate request hits.

## Models

A valid sample is `(initial, count, compute, frames)`. Each frame applies a dictionary of edits before serving a tuple of question IDs. The pure deterministic function may read inputs and ask lower-numbered questions, up to 24 levels deep. Values are exact integers from −10¹⁸ to 10¹⁸ excluding booleans, strings, bytes or `None`. The analyzer assumes the valid-input contract. It does not implement the extension's full error handling.

* `direct` shares answers only within one frame.
* `exact` assigns one bit to each input.
* `modulo` uses `i % 1024`, as in the [bounded-mask design](../../masked/README.md).
* `mixed` uses `(i ^ (633 * (i >> 10))) & 1023`. The odd step gives each of the first 1024 aligned blocks a different XOR offset. Each block permutes the low ten bits. The mapping preserves the first block and repeats after 2²⁰ inputs.

The three caches start each body with an empty mask. A read sets its bit. A child contributes its entire mask, even on a hit. Recomputing replaces the old mask even when the answer stays equal. Changes require a different type or value. The analyzer eagerly removes intersecting entries on every effective edit batch. This gives the same body misses as checking for any intervening write when next asked, including edits that later reverse.

A folded mask can evict an entry earlier. Every cached parent covers all inputs used by its children, so an exact hit implies the entire path it would take is still valid in the exact cache. Any additional traversal from a folded miss follows that same path. Every exact body call must therefore also occur under each fold, counting distinct frame and question pairs. The analyzer checks this inclusion and the reverse inclusion of retained cache keys.

## Reading the counters

The result includes input and question counts, frames, requests, empty frames, submitted edit slots, effective edits, frames with changes and `empty_effective_frames` with changes but no demand. `checked_positions` is three times the number of requested positions.

| Policy suffix | Work counted |
| --- | --- |
| `_calls`, `_reads`, `_asks` | Executed bodies and their raw accessor calls, including repeats |
| `_root_hits`, `_nested_hits` | Memo hits from requested positions or child lookups |
| `_change_bits` | Distinct changed bits summed over batches |
| `_read_bits` | Transitive mask populations summed over executed bodies |
| `_invalidations` | Live entries removed, including those never requested again |

The last three apply only to persistent caches. For each fold, `_collision_invalidations` counts removals without a corresponding exact invalidation in that frame. An intervening real write or a lack of demand can prevent extra work. `_extra_calls` counts the actual surplus over exact and `_extra_nested` counts the subset triggered by children. `shared_extra_calls` counts surplus pairs shared by both folds. `_dependency_merges` sums exact minus folded bit counts over the same set of bodies executed by exact. Merging two reads need not cause a miss.

## Controls and limits

The independent checks keep raw input sets and validate them lazily against write timestamps. Two controls request 16 leaves twice, with one change to slot 0. Reading slot `1024*q` costs 32 modulo calls and 17 mixed calls. Reading `1024*q + (633*q) % 1024` reverses those counts. Exact uses 17 in both cases. Neither fold wins for every layout.

This offline comparison scans cached entries on effective edits. It stores at most one answer per question per policy, plus masks, current inputs and frame scratch space. Exact masks grow with the largest slot read. No timing, memory-saving or native performance claim follows from the control counts.
