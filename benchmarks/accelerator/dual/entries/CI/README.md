# Reusing intermediate results in a two-stage map

A print queue receives line counts for documents and makes a page label for
each one. At 40 lines per page, 41 and 80 lines both produce the intermediate
value 2 and the label `2 pages`. A queue can contain distinct line counts
and still offer many chances to reuse a formatted label.

## First call

Batches shorter than 32 go straight through two nested maps. For larger
batches, the prefix length is the integer part of the square root of twice
the batch size, capped at 192. This lets the number of pairs in the sample
grow roughly with the batch size while limiting the initial work.

If the prefix has one eligible input type and at least a quarter of its
positions repeat a key, the outer dictionary maps inputs to final answers.
On a miss, a second dictionary can share answers across distinct inputs.
Otherwise the outer dictionary operates directly on the stream of prepared
values. This avoids building a table of mostly distinct inputs.

Each prefix answer becomes part of the output. The function resolves it
before requesting the next prepared value. Fewer than two outer hits send
the remainder to direct mapping. After that decision, a hit needs a type
check, a dictionary read and an append. Each additional prefix-sized group
of misses triggers another check for at least two hits since the last check.

## Safety and costs

Only exact integers, strings and bytes qualify. The outer dictionary accepts
one exact type. A change of type ends that lookup path. The second dictionary
pairs each eligible intermediate with its type so bytes and text stay separate.
Ordinary dictionary equality distinguishes colliding keys. Results such as
false, zero and None are stored without testing their truth or identity.

The lookup exception handler surrounds only retrieval and list append.
Callback errors propagate. An explicit StopIteration becomes RuntimeError.
When a map ends early, the final length check raises RuntimeError without
resuming the iterator or returning a partial reply.

Each dictionary is local to the call and clears before inserting a 4,097th
key. The output list and final tuple take linear space. Sampling, hashing
and extra storage can outweigh savings for cheap functions. An early exit
can miss a repetitive suffix, and a table reset can discard popular keys.
