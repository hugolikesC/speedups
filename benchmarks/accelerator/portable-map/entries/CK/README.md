# Reuse repeated values across changing stretches of a batch

A batch might start with distinct labels, switch to repeated labels and
then introduce an entirely new set. The mapper checks each block for reuse
as it goes. A run of unique labels never disables reuse for the rest of
the job.

Very short batches go directly through map. Before comparing or hashing
any inputs, the other path checks every element for the same exact built-in
type. Only strings, bytes and integers qualify. A failed check sends the
whole batch through map in input order. A constant eligible batch needs
one callback and tuple repetition.

## Switching paths

The mapper collects the distinct keys in a block in insertion order.
When they are all new and unique, map writes their replies in the same
order. The mapper keeps the ordered keys but delays associating them with
the replies. If the next block overlaps, it can pair those keys with the
previous output without calling the function again.

For repeated keys the mapper fills a dictionary in first occurrence
order. It can then copy known replies directly until a lookup misses.
The next block starts at the first unanswered position. A completely
unrelated block replaces the dictionary. If combining two overlapping
sets might exceed capacity, only entries needed in the current block
survive. Eviction may cause a later occurrence to be computed again.

The callback must be pure and its results immutable. Membership tests
distinguish absent keys from cached false values. Callback exceptions
propagate. A short result from map signals that the callback raised
StopIteration, which becomes RuntimeError. Direct calls translate the
same exception explicitly.

## Costs and limits

The reusable dictionary holds at most 4096 keys. Block slices, temporary
key storage and any slice of previous replies are also individually
bounded by 4096 entries. Large jobs build the ordered output in a list
before converting it to a tuple. All state belongs to one call.

Reusing even occasional expensive results can justify checking entire
blocks. Cheap callbacks on distinct inputs still pay for type checks and
hashing. Slight overlap can trigger a dictionary rebuild for little
benefit. Alternating disjoint sets can repeatedly evict useful entries.
