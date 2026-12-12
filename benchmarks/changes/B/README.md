# Incremental evaluation after edits

`candidate.run(evaluate, initial, frames)` yields a fresh list of answers
for each `(delta, requests)` pair, preserving request order and duplicates.
The iterator applies each complete edit before answering that frame and
yields before advancing. Keys and request IDs are strings. Stored values
are strings, bytes or integers, excluding Booleans. A delta value of
`None` deletes a key. Keep the base stable and supply all edits as deltas.

The evaluator must be deterministic and pure. Its only inputs are the
request and the values returned by `read(key)`. Missing keys read as `None`.
Results may be integers, strings, bytes, Booleans or `None`. A large base
is accessed lazily, with explicit deletion markers preventing an old value
from becoming visible again.

## How it skips work

Each tracked evaluation creates one token shared by all keys it reads,
including missing keys. An edit looks up readers of the changed key and
empties their tokens. Empty tokens on other keys cannot invalidate a later
evaluation of the same request. Assigning the same type and value leaves
the answer valid.

If a token survives, all reads from its evaluation still have the same values.
Starting with the first read, determinism therefore gives the same next
read or return at every step. A changed branch invalidates the old answer
as soon as a value that controlled the branch changes. Hits need no scan
of the previous reads.

When the request list repeats, a private answer list can be copied or
patched at affected positions. Building the position index waits until a
sparse edit justifies it. Each caller receives its own list.

## Limits and checks

Tiny batches, many new IDs and frequent invalidations can favor direct
evaluation. The method can temporarily bypass tracking in those cases.
Timings and sampling affect the choice of strategy only. A popular key can
still invalidate many answers. Memory includes the edited state, deletion
markers, cached answers, the last request list and its index, and reverse
links. Old links can persist until an edit or a periodic cache reset.

Run `python3 -B check.py` with Python 3.10 or later. The 780 generated
frames check changing paths, repeated and absent reads, exact types, input
stability, independent iterators, reused input containers and output lifetime.
A separate example requests 64 slots in 24 frames. After the first frame,
one slot changes per frame. It uses 87 evaluations for 1,536 positions.
This measures callback work only. Elapsed time also includes indexing,
edits and output.
