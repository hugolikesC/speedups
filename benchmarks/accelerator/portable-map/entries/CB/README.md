# Build a result table where keys repeat

Short batches go straight to map. For longer inputs, reuse requires every
position to have the same exact built-in type, either int, str or bytes.
The check compares types by identity. If it fails, the callback runs once
per position in order, without hashing or comparing input values. A uniform
eligible tuple needs just one result.

The remaining batches use blocks of at most 2,048 positions. A block of
known keys can gather its answers directly. Otherwise a dictionary collects
distinct keys in first-occurrence order. Filtering out previous hits leaves
only the keys that need calls. The callback runs outside the lookup error
handler, so its own errors propagate. Each map checks its output length
because a callback raising StopIteration can end iteration early.

If every position is new, the mapped tuple is already in order. The code
skips building a result table for it unless the next block starts with one
of its keys. A later repetitive block still gets its own decision. Blocks
with repeats add the new results to the table and gather by the original
keys. Membership depends only on input keys, so False and None work as
ordinary cached results.

The table retains at most 2,048 keys. When an insertion would exceed that
limit, only current hits survive before the new results go in. The distinct
keys for the current block occupy at most another 2,048 entries. Output
chunks and the final tuple use linear space. Nothing persists across calls.

Repeated expensive conversions can justify the type pass and dictionary
work. Cheap functions, mostly new keys and heavy hash collisions can make
direct mapping preferable. A long cycle can miss reuse when a key returns
after eviction or the first key of the next block gives no evidence of
the repeats that follow.
