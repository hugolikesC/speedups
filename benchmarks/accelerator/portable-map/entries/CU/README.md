# Finding repeated inputs with a sparse ruler

This batch map assumes a pure function with immutable results. Below 32
items it calls the function directly for each position. Before comparing
or hashing any input, it checks the entire tuple for one exact type among
`int`, `str` and `bytes`. A mismatch ends the check and selects direct
mapping for the whole job. A few identical references can trigger a full
count to verify a constant tuple, which needs just one result.

## Choosing where to reuse results

For each block of 4097 positions, look for equal values in a small sample.
Take the first 64 positions, every 64th position thereafter and the final
position, without sampling any position twice. The last partial block looks
back into the preceding block to complete its sample window when possible.

In a full window, every distance from 1 to 4096 occurs between two sampled
positions. Round the distance up to the next multiple of 64, including the
distance itself if already divisible. That multiple is sampled, and its
difference from the desired distance is in the initial 64 positions. The
final position covers the last distances in shorter windows. Thus a window
that repeats exactly with any such period shorter than the window must show
an equal pair. A sample alone never establishes equality for another pair.

An equal pair selects a job-local LRU cache keyed by the actual values.
The cache can hold 4096 keys. For a job of at most that size the input
itself bounds the key count, so eviction tracking is unnecessary. A window
with no equal pair selects direct mapping. The cache survives a direct
stretch without inserting its distinct inputs. Adjacent blocks with the
same decision share one `map`. On a switch, `islice` feeds exactly the
pending segment from a single iterator. No callback runs during sampling.

Each map consumes positions in order. Only an exact cache hit or a verified
constant tuple can skip work. Counting the emitted values after each map
detects early termination from a callback raising `StopIteration` and
turns it into `RuntimeError` before processing more positions.

## Trade-offs

Expensive functions on recurring values can benefit even after a long
unique prefix. Scattered repeats can escape the sample. One accidental
match can send a mostly unique block through the cache, and eviction can
force recomputation. Type checks, hashing, cache setup and the extra call
on misses can outweigh savings for cheap functions.

Besides the cache and returned tuple, sampling uses at most 128 values at
a time. A change of method requires a temporary output list holding one
reference per result. A job with one method builds the tuple directly.
