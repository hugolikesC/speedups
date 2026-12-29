# Reusing a stage only while it finds repeats

A display ticket such as `A/13` asks for room for 13 cards. The first stage reads the quantity. The second rounds up to whole rails of 12 cards. Tickets `A/13` and `C/13` each need two rails. They have different input keys but share the prepared quantity. For such a stream, testing for repeated tickets can be wasted work even when caching the second stage is useful.

## Choosing where to look

Jobs below 64 items use nested maps directly. Longer jobs start with 16 ordinary output positions. Each input hit skips both calls. Otherwise the first stage runs, and a prepared hit can skip the second call. The algorithm never repeats a call to collect evidence.

Two hits at a stage keep its lookup active for the next window. Windows grow to 64, 256 and then 512 positions while a stage saves calls on at least a quarter of the positions. A stage that falls short switches off. When sustained reuse ends, both stages get another short window immediately.

After a quiet window or a failed first expansion, nested maps process a stretch without hashing keys. The spacing between checks grows from 128 to 2,048 positions. A few early repeats alone cannot reset that backoff. The spacing shortens near the end, and short tails finish directly. These decisions can miss a late burst or sample an unrepresentative part of a cycle. Cheap callbacks may cost less than the checks.

## Exactness and storage

Each job has independent tables for input and prepared keys. Separate dictionaries for exact integers, text and bytes prevent cross-type comparisons. All other types bypass that stage's table. Entries point to earlier output positions so even a false, unhashable or otherwise opaque answer needs no inspection. Each position finishes before the next begins.

Before each window a stage reserves room for every position to be new. If that could exceed 4,096 keys across its three dictionaries, it starts fresh. This can discard useful entries. The output list and tuple grow with the input. Direct slices are bounded by the check spacing.

Callback errors propagate. The explicit loop converts StopIteration to RuntimeError. Nested maps can treat that exception as exhaustion, so the direct path checks the number of completed positions before continuing or returning.
