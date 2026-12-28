# Choosing direct evaluation or reuse at each stage

Call `make(score, post, initial, k, capacity)` once per stream. Pass each frame to `apply(items, changes)`. Use `None` for a plain calculation or a dictionary of integer fields for a watched one. A watched score receives the key and a reader. All replacements take effect before evaluation, including those on empty frames.

## Admission

The source table maps each key to its final value. A hit bypasses both callbacks. On a source miss, an independent second table can reuse the transformation of an equal raw score. Many distinct keys can produce the same few scores.

Each stage samples up to 24 positions at the beginning, middle and end. It counts duplicates and distinct cached keys. Concentrated repeats or overlap with a previous sample can trigger a full check. A cold sample contains keys only and never supplies answers.

For n positions with m distinct uncached keys, grouping needs m evaluations. The observed saving n − m sets a credit from zero to four in whole quarters of n. At zero credit a sample normally needs one third potential hits and a full check needs one quarter. Higher credit lowers those thresholds. After a fully covered evaluation, the next request tries a direct dictionary gather first. A miss falls back to normal admission.

A recurring sample can justify filling a table even before a hit. Two consecutive cold surveys let the stage skip its next two surveys. When both stages bypass surveying, nested maps pass scores straight to the transformation without a raw-score tuple or read tracing. Cold frames of at most four items take this direct path immediately. Thresholds affect work only.

For example, take twelve disjoint batches of 90 consecutive integers, a score equal to the remainder modulo four and capacity four. The source has 1,080 distinct arguments. The transformation stage encounters just four arguments and calls the transformation once for each on the first frame. Gathering the ordered answers still visits each position. A reusable runtime can apply this separation even when the first callback has dynamic field dependencies.

## Validity and order

Only watched scores admitted for future reuse record reads. A reverse index associates every field read, including branch selectors, with its dependent keys. Changing a field invalidates those keys before any new lookup. Replacing a field with the same value has no effect. If every previously read value is unchanged, a deterministic callback follows the same path and produces the same result. Branch changes establish new dependencies during recomputation. An old edge left on another field can force an extra miss, never a stale hit. Pure transformations depend only on their integer inputs.

The gather step uses the original sequence, preserving order and duplicates. With positive k, a first maximum, a stable largest-k selection or a stable descending sort ranks **positions**. A repeated ordered frame can reuse its complete immutable answer only when it fits the capacity and every key belongs to the live source table. Any source invalidation discards that shortcut.

## Costs and limits

With ordinary integer hashing, grouping and gathering take expected linear work in the frame length, plus callbacks, field reads and ranking. Sorting takes O(n log n) comparisons. Small k can use O(n log k) selection, and k equal to one needs a linear scan. An incorrect hot prediction can pay for a partial gather as well as a full check.

Each table retains at most C distinct keys for capacity C. A cold pilot replaces the table. A frame too large to retain can still use temporary grouping. Each admission charges a slot even if a stale reverse edge already mentions that key. Before exceeding C the stage keeps current hits, intersects the reverse index with those hits and resets the slot count. With F fields the persistent bound is O(F + C + CF) references, including any saved frame. Reclaiming old dependency sets can cost O(CF) work. Capacity zero retains only the fields and fixed bookkeeping. Integer sizes, hashing and callback costs are separate.

Dispersed repeats can evade the sample, and a bypass can miss an abrupt change. Heavy churn can make tracing and eviction more expensive than evaluating cheap functions. A production runtime can bypass both the lookup and the observer until there is renewed evidence of reuse.

Run `python3 -B check.py` for hand-calculated examples and bounded differential checks of all four reply modes, changing dependencies, earlier answers and cache limits.
