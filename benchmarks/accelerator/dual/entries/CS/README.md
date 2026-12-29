# Reuse intermediate values without reordering calls

An index can map distinct entry numbers to the same page. With four entries
per page, preparing entries 0 through 3 gives page 1 each time. A second
function that builds a page caption can reuse its answer for all four entries.
The two functions still run in order. The caption for one entry is resolved
before the next entry is prepared.

## Choosing where to reuse

Short jobs use two lazy maps directly. For larger jobs, the code samples
adjacent pairs of inputs at spaced positions. It tests for duplicates only
after verifying the sample has one exact eligible type. A sample repeat
prompts a complete type check using the built-in type and identity operations.
If the entire tuple has that type, a lookup on the original key can skip
both functions. A constant tuple needs just one pair of calls.

Other jobs keep preparation lazy and divide the work into windows of 512
positions. The first 32 positions of each window produce real answers through
the intermediate lookup. A hit keeps that lookup active for the remaining
positions. Without a hit the rest go straight to the second function. The
next window tests again. No item is evaluated in advance or retried.

## Exactness and limits

Only exact integers, strings and bytes can be keys. The intermediate lookup
uses one argument for integers and text, which cannot compare equal. Bytes
use two arguments with a type tag first, avoiding text and byte comparisons
even under strict warnings. Every other type bypasses that lookup, including
booleans and subclasses. Result values are never examined for a cache hit.

Each lookup starts empty and keeps up to 4096 keys, evicting the least
recently used entry when full. The caches wrap local functions and expire
at the end of this call. Their memory use depends on the sizes of the keys
and results. The complete output takes space proportional to the job length.

Map treats a callback's StopIteration as exhaustion. Every consumed segment
must therefore produce its full length before processing can continue.
A short result raises RuntimeError. Other callback exceptions propagate
directly, including KeyError.

Sampling can miss scattered repeats or enable caching on a mostly distinct
window. Type checks, cache setup and misses can cost more than a cheap
transformation. Repeated keys separated by many distinct keys may be evicted.
