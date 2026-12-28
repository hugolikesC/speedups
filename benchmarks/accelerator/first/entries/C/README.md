# Reuse actual reads and repair a short ranking

`run(score, post, k, payload)` processes one job. A job contains initial field pairs and ordered frames of replacement pairs and integer items. Empty initial fields select `score(item)`. Otherwise `score(item, read)` can read the current fields. Changes take effect before the frame, even on an empty request. Both callbacks must be deterministic, and every varying input to the score must come through the reader.

With `k=0` each reply contains all final values. Positive `k` returns the best positions in descending value order, breaking ties by earlier position. The outer tuple retains every frame reply. All working state is local to this call.

## Paying for a cache only when reuse looks plausible

The direct path needs no dependency index. A prefix of up to 16 keys provides evidence of duplicates. Otherwise the code checks for overlap with the next request, taking account of how many fields will be replaced. This can inspect the entire next tuple. Only the input is inspected. No callback runs on a future request. Identical requests with unchanged fields can reuse the whole preceding reply.

When caching, a miss computes the final value once per item. A watched miss adds that item to a set for each field actually read. A new cache on the last frame can skip subscriptions. A changed field invalidates its subscribers before the next lookup. If more than half the cache is implicated, the program discards it and briefly pauses admission based on future overlap. Repetition inside a batch can still justify caching.

If all fields observed by a computation stay equal, it takes the same branches and returns the same answer. A change to a branch selector triggers a fresh evaluation when the item is requested. That evaluation records the new reads even if the output stays equal. Old subscriptions to other fields can cause extra invalidations until those fields change or the cache is discarded. They cannot supply an obsolete answer.

## Updating positions and preserving ties

Only a repeated request with sparse invalidations and another matching request ahead can trigger construction of a position map. It records every occurrence of each item. Later changes update the working values at those positions. The returned tuples remain immutable.

For a small ranking, the code considers the previous winners plus changed positions whose old or new value reaches the old cutoff. Every omitted position still ranks strictly behind the previous last winner. A short ranking is therefore sufficient when its new last winner ranks at least as high as the old one, including the position tie break. Otherwise the code ranks the entire updated array.

For example, let the highest four values in position order be 30, 20, 20 and -7 with all other values lower. The first two positions win. If position 1 falls to -7 and position 3 rises to 20, position 2 must take second place. A check on score alone could incorrectly accept position 3. The position test detects the drop and forces full selection.

## Costs and limits

For n positions, comparing requests, building a position map or emitting a changed full tuple can each take linear work. Sparse updates visit invalidated subscriptions and changed occurrences. A short ranking over m candidates takes O(m log m) work. Full selection uses a maximum for one winner, a heap for small k or a stable sort. Storage includes the field dictionary, retained item values and read links, a current value array, optional position lists and the requested output. The cache can span different requests and has no fixed byte limit.

A repetitive prefix can hide an unrelated tail. A shared field can invalidate almost every item. A short run may end before the position map repays its cost. Cheap callbacks, many conditional reads and frequent changes near the last winning position can all favor direct evaluation.

Run `python3 -B -bb check.py` with Python 3.10 or newer. It checks complete answers and exact types against fresh per-position evaluation and full sorting, including equal-output branch changes, duplicate positions, tied cutoffs, empty frames, large signed integers and seeded jobs.
