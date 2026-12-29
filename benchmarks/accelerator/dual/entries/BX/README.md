# Reuse the position of a completed answer

Consider labelling parts packed twelve to a box. The first stage divides
the zero-based serial number by twelve and rounds down. The second formats
a one-based box label. Parts 0 and 11 are distinct but both yield
`Box 001`. Part 12 starts `Box 002`.

For fewer than 16 items the calculation runs directly. Otherwise a short
prefix and some evenly spaced inputs are checked for a repeated key of
the first item's exact type. A repeat enables an input index. The second
stage always gets its own index on these longer jobs, so even completely
distinct serial numbers can share formatting. Sampling calls neither
callback.

## Why positions work

Each index maps a key to a position in the growing answer list. A miss
reserves the next position and yields the key for processing. Before that
index resumes, either the next stage supplies an earlier answer or the
caller appends the newly computed result. Thus every later hit can copy
a completed value, including False, None or an unhashable object.

Consecutive equal keys reuse the saved position without another hash.
This position matters because an input hit can append a different answer
between two equal intermediate keys. Longer periods use dictionary
lookups. Each stage has separate dictionaries for exact integers, strings
and bytes. All other types pass through that stage without comparison or
hashing. A dictionary miss is an absent position. Callback exceptions
propagate. A callback raising StopIteration produces a RuntimeError,
including when map signals the problem by ending early.

## Space and trade-offs

Each stage holds up to 4096 distinct keys across its dictionaries. The
next new key triggers compaction, retaining alternating entries in each
dictionary's insertion order. This leaves some older results available
when a long cycle wraps. Discarded keys can require recomputation. The
output list also takes space proportional to the input length while the
final tuple is built. All tables belong to one call.

The sample may overlook input repetition or trigger an unnecessary index.
Cheap callbacks, long runs of distinct intermediate values and colliding
hashes can make dictionary work expensive. Compaction can also discard
the particular keys a later run needs.
