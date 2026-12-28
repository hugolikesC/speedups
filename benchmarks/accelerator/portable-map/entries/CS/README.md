# Bounded reuse for a single map

Short inputs go straight to map. Before comparing or hashing any items, the
other path checks that the entire tuple has one exact type drawn from int,
str and bytes. A single different type,
even at the last position, sends the entire tuple to ordinary evaluation.
This keeps equal integers and booleans distinct and avoids invoking custom
comparison or hash methods. A constant eligible tuple needs only one call.

The remaining work proceeds in blocks of up to 1024 positions. An exact repeat
of the preceding block reuses its complete answer. A direct pass initially
keeps its ordered inputs and results together. If the next block starts with
one of those inputs, the code indexes those pairs before processing it.
This can save expensive calls even when the first block contained no repeats.

The first and middle keys probe the current table. When both miss, a sample
of adjacent pairs checks for repeats within this block. Without evidence of
reuse the callback runs directly. Sampling resumes on each new block, so
unique traffic at the start cannot permanently disable reuse.

On the lookup path a complete hit gathers values in input order. A miss
collects distinct missing keys in their first occurrence order and evaluates
only those keys before gathering. Dictionary equality resolves hash collisions.
No callback result serves as a missing marker. If map stops before producing
one value per supplied key, the callback raised StopIteration and the code
raises RuntimeError.

The table and any pending direct block together represent at most 4096 keys.
A direct block reserves its full length, clearing the table if necessary.
When new misses would overflow the table, only entries used in the current
block survive. Temporary keys and gathers are block sized. The result list
and final tuple take space proportional to the input length. Nothing persists
between calls.

Type checking, sampling and building tables can cost more than a cheap
callback. A sample may miss a short repetitive region or overstate reuse.
Blocks that change order frequently or exceed the key budget can require
fresh calls. Long strings and many hash collisions add lookup cost.
