# Reuse complete blocks and repeated values in a single map

Small batches go straight to the callback. For larger batches, a pass over
the exact types must establish that every item is an ordinary integer,
string or byte string of the same type. The pass uses identity only on
types. Mixed inputs, subclasses and other objects take the direct path
without any comparisons or hashing of their values.

The algorithm examines each block of up to 512 positions independently.
A stretch of unique labels at the start therefore leaves later blocks free
to exploit repetition. Three recently computed blocks can supply a whole
answer or the matching prefix for a short final block. Equal byte strings
may come from separate allocations.

Inside a new block, the first two occurrences of its middle value suggest
a period. The algorithm checks the entire overlap at that distance. If it
matches, each position beyond the first period equals the one a period
earlier. Repeating the corresponding output and taking a final prefix is
then exact. A constant block needs only one value.

An irregular block can use a dictionary of earlier answers. A unique
middle value and no sampled hits favor direct evaluation. On a lookup
miss, distinct missing keys retain first occurrence order. The code
generally skips grouping if it would save fewer than a quarter of the
calls. It clears the dictionary before an insertion would exceed 2048
entries. Clearing can require a fresh calculation for a previously seen
value. Hash collisions still require equality, and no result value acts
as a missing marker.

All callback batches check the number of returned values. A callback
raising `StopIteration` ends Python's map early, so a short result raises
`RuntimeError`. Other callback errors propagate.

The value dictionary, three saved blocks and current block together cover
at most 4096 distinct keys. Temporary indexes use only current block keys.
Output assembly holds a list of references while creating the final tuple.
All reuse state belongs to this call.

Cheap callbacks, mostly unique inputs and isolated repeats can leave the
type pass, slicing and grouping costs unrecovered. A single unusual middle
value can hide repetition. Long keys and hash collisions add comparison
work, and a cycle longer than the saved history can evade block replay.
