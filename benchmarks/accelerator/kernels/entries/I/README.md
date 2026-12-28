# Reuse postprocessing across different input keys

Call `kernel.make(score, post, initial, k, capacity)` once, then
`stream.apply(items, changes)` for each frame. Use Python 3.10 or later.
The callbacks must be pure, deterministic and total over the supplied
integers. With `initial=None`, score receives a key. With a dictionary,
score also receives a reader for the private copy of the fields. Absolute
replacements take effect before scoring. A full reply preserves order and
duplicates. A positive k selects positions by descending final value with
earlier positions first. All replies are immutable tuples.

## Delay the second index

First decide whether to group source keys. Separately inspect the actual
intermediate scores, since distinct keys can project to the same value.
When repetition looks common, use a dictionary keyed by score and call
post only on misses. Otherwise map post directly. If space permits, save
the aligned score and result tuples with a small index of sampled scores.
A tiny intervening request can use spare space without evicting those
tuples. A later batch can reuse identical vectors, copy verified matching
ranges, or promote the saved pairs to a dictionary when many sampled
scores recur in a different order. This delayed indexing is transferable
to any pipeline with a pure second stage and exact comparable inputs.

For a vector of length n above 64, let d be the integer square root of
2n. Sample the first d positions, then multiples of d and their immediate
successors below n. At n = 4096 this takes 180 positions. For displacement
t in 0 through n − 1, take the next multiple j of d at or above t. If
j < n, positions j − t and j are sampled. Otherwise use n − t and 0.
Their difference modulo n is t, and advancing both positions one place
modulo n gives another sampled pair. Thus a rotation of distinct scores
has at least two sampled matches when both complete vectors reach this
stage and the first vector remains saved. One match identifies the shift.
Both ranges are compared exactly before copying the corresponding results.
A full rotation then needs no fresh post calls. For a partial shift, any
uncopied range is evaluated directly. A false match can cost work but
cannot authorize a wrong copy.

## Correctness and limits

Watched cache entries record each distinct field read. A changed field
invalidates all its readers. Every surviving entry follows its previous
deterministic read path because all answers along that path are unchanged.
Reevaluation replaces the dependencies even if the result stays equal.
Untracked ordered snapshots expire on any real change. Ranking uses first
maximum, stable heap selection or stable sorting, preserving position ties.

For n items, direct evaluation and verified copying cost linear work plus
callback costs. Sampling a large vector costs O(√n) expected dictionary
work. Promotion costs O(n). Frames exceeding both capacity and 4096 use
4096-key chunks for fresh scores. Ranking costs up to O(n log n), or
O(n log(k + 1)) with a heap. With F fields, capacity C and E recorded
key-field pairs, persistent storage uses O(F + C + E) entries, E ≤ FC.
Each stage keeps at most C distinct keys across frames. Zero capacity
retains only field state between requests. Temporary tables and tuples
can take O(n) additional entries. Invalidation also visits affected
reader lists and removed dependencies. Integer size and hash collisions
can increase costs.

Samples can miss scattered repetition or overstate reuse. Cheap callbacks,
sparse overlap and frequent invalidation can make indexing and copying
more expensive than direct execution. No elapsed speedup is assumed.

Run `python3 -B check.py` with assertions enabled. The checks compare
against direct scoring and sorting, exercise tiny and large frames,
rotations and a deceptive partial match, and verify prior replies,
caller inputs, dependency links and capacity limits.
