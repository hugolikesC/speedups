# Record field reads only when a batch returns

`candidate.run(score, post, k, payload)` handles one job. A frame applies
its field replacements and supplies an ordered tuple of integer keys. With
an empty initial field set the call is `score(key)`. Otherwise the call is
`score(key, read)`. The result for each position is `post` of that score.
Zero k returns all results. Positive k returns the best k positions, highest
result first and earlier position first on ties.

## First use

A one-frame job bypasses the replay cache. When the first replacements
cover the entire field set, they initialize the working dictionary directly.
A fresh batch normally runs both stages without recording dependencies.
For plain inputs the two functions are composed with built-in `map`.

For at least 96 items the first 32 keys provide a cheap check for repetition.
Four or more repeats justify trying a small set in bounded chunks. The
candidate builds a table of final results only if the full batch contains
at most 256 distinct keys and at most half as many keys as positions.
Otherwise it scores directly. The sample never authorizes reuse by itself.
An exactly uniform input needs one result for full output. For a ranking,
all its positions tie regardless of the current fields.

## Replay within the job

For each batch, the length and three sampled keys select one of 16 slots.
A slot can be reused only after comparing the complete ordered tuple.
Collisions can evict a useful reply. No cache survives the job.

Each slot holds a reply and the field version where it was last valid.
Any nonempty replacement list advances the version. An untraced reply at
the current version can survive a list of no-op replacements. The first
time the same tuple needs fresh work, a dictionary records the value of
each field requested during that computation, unless the job is ending.
A repeated read uses the value already recorded in that frame.

At the same version, only new replacements need checking against the
record. At an older version, the candidate checks every recorded name
against current state after applying all replacements. A missing record
requires recomputation in that case. Updates still commit on a cache hit.

Pure deterministic callbacks observing only the supplied fields must
follow the same branches when every recorded read has the same answer.
A changed dependency triggers recomputation and a new record even if
the final reply happens to stay equal. For example, a selector may switch
between two equally stocked bins. Future changes to the new bin matter.

## Costs and limits

For n items, comparing equal tuples can take O(n) work. Fresh mapping
is linear plus callback costs under ordinary hashing. Ranking uses the
first maximum for one winner, a stable heap for small k in O(n log k),
or stable sorting in O(n log n). The heap and sort see positions in
ascending order. Frame scratch is O(n) plus field data. The 16 slots
reference existing input and output tuples and can each retain up to
one value per field. Integer size also affects storage and operations.

Scattered duplicate keys can escape the prefix check. A repeated prefix
followed by many new keys wastes a scan. Changing one relevant field can
force a full batch to run again. Cheap callbacks, short frames and lists
that share long prefixes can make bookkeeping expensive. All thresholds
are heuristics.

Run `python3 -B -bb check.py` with Python 3.10 or newer. The checks compare
every position or winner with direct evaluation and a complete stable
ordering. Cases include identical sampled keys on different lists, branch
changes hidden by rounding, large signed integers and empty frames.
