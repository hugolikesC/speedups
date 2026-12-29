# Selective reuse in an ordered two-stage map

A stock list can have distinct bin codes such as `tea/03` and `tea/19`. Preparing either code gives the section `tea`. Both positions need the sign `TEA shelf`. A table of signs by section can avoid formatting the same sign twice. When a bin itself repeats, its earlier answer can also skip parsing.

## Deciding when to keep a table

Fewer than 12 items go straight through nested maps. For larger requests, equal eligible first and last items let the final position reuse the first answer. Another match at the second or middle position enables a raw input dictionary for that exact type. If both checks succeed, a full comparison can prove that a single answer fills the whole tuple.

The first window resolves real requests in order and records the final answer for each eligible intermediate. Its length is the integer square root of the remaining count, limited to 8 through 128. Two avoided finish calls justify a longer window. Subsequent windows double up to 512 positions while saving at least one in eight finish calls and at least two calls.

A poor window switches to nested maps. When the request spans at least twelve initial windows, there is one chance to resume indexing at the midpoint using earlier entries. This bounds the work spent looking for reuse when almost every key differs. There are no trial calls or extra passes through the callbacks.

## Exactness and costs

Only exact integers, strings and bytes enter a lookup. Intermediate dictionaries are separate by type, so even colliding text and byte strings never meet in a comparison. Other types bypass reuse at that stage. A private missing marker keeps false and empty results usable. A miss resolves the current finish before the next prepare. Callback errors propagate. A shortened map signals callback StopIteration and raises RuntimeError, as does a StopIteration in an indexed window.

Each stage clears its own entries before exceeding 4,096 keys. The intermediate limit covers all three types together. Temporary input slices hold at most 4,096 positions. Output storage grows with the request.

Hashing, type checks and dictionary maintenance can cost more than a cheap finish. Rare raw matches may never enable input indexing. A repeated region entirely inside a direct span can be missed, and a large working set can repeatedly fill the tables. These choices affect the number of evaluations, while the required pure callbacks keep the answers interchangeable.
