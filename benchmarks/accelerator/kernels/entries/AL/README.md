# Rank a repeating frame from one verified period

`make(score, post, initial, k, capacity)` creates one online processor.
Each call to `apply(items, changes)` installs all field replacements, then
returns the projected values or the top k positions. A plain stream uses
`initial=None`. A watched stream owns a private copy of its fields.

## Reuse within a frame

For at least 16 items, search the first 128 positions for a period of at
most 64 with at least two copies. A candidate shift must align the first
item and pass an exact overlap comparison. If the frame extends beyond
the sample, compare the whole frame with repetitions of the candidate
and a possible partial copy. Only one candidate gets this full check.
Failure leaves the original tuple intact.

A deterministic calculation against one field snapshot gives equal
answers at equal phases. Evaluate the verified block once and expand its
results for a full reply. For a ranked reply, the same check can also
find a period after projection even when all input keys differ.

For each distinct final value, collect its offsets in the block. Visit
values in descending order, then cycles in ascending order, then offsets
in ascending order. Omit positions beyond the partial last cycle and stop
after k positions. This gives the required tie order. For example, repeat
`(4, 2, 4, 1, 3)` five times and append `(4, 2, 4)`. The first twelve
positions are 0, 2, 5, 7, 10, 12, 15, 17, 20, 22, 25 and 27. The next is
4. Enumerating all occurrences of offset zero first would break the tie.

## Watching conditional reads

Cache the projected answer per source key and separately cache the post
function by its integer input. A watched miss records the set of fields
actually read. If all those values stay equal, a deterministic callback
takes the same branches and issues the same reads. A field change thus
invalidates only its indexed readers. Repeated reads create one dependency.
A changed branch installs its new dependencies even if the projected
answer stays equal.

One transferable shortcut uses the reverse index for a shared routing
field. Its readers are a subset of keys with nonempty read sets. Equal
cardinalities prove that all watched entries are invalid. Discard both
dependency indexes together while keeping read-free answers and the post
cache. A change with no readers only updates the field dictionary.

An unchanged retained frame with no invalidations returns its last reply.
An exact prefix extension or truncation of a sufficiently long valid
block reuses its mapped prefix. Equal projected blocks at equal total
length also allow reuse of the last answer after revalidation.

## Limits and costs

With capacity C, an overflowing source cache retains the first C distinct
keys of the current block. Every surviving miss must be among the first C
misses, so later misses can read the current fields directly without
recording dependencies. The post cache keeps at most C entries by insertion
order. No ordered tuple longer than C is retained. A long periodic input
can still leave its short block in the cache. At zero capacity all result
caches are cleared after each frame.

For F fields and E retained dependency edges, live entries take O(F + C + E)
space, with E at most FC. Field replacements cost an expected dictionary
lookup each plus work proportional to discarded entries and edges.
Overflow can require rebuilding the retained dictionaries. These bounds
assume ordinary integer and hash costs. Temporary frame storage can be
linear in input length n, including the full comparison and output.

Verifying a long candidate still reads O(n) items. For a block of size p,
ranking after verification takes O(p log p + k) work with ordinary hash
costs. Without a period, selection uses a maximum, a heap for small k or
a stable sort. Short irregular frames, nearly repeating data, frequent
routing changes and cache churn can cost more than direct evaluation.

Run `python3 -B check.py` for direct comparisons, repeated and changing
reads, partial cycles, projected ties, empty inputs, retained replies,
independent field copies and cache limits.
