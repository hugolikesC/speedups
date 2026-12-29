# Reusing ordered two-stage conversions

A ticket shop puts tickets 1 through 50 in tray 1, tickets 51 through 100
in tray 2 and so on. The first callback finds a tray number. The second
formats its label. Tickets 51 and 100 are distinct, yet both need "Tray 02".
A repeat of ticket 51 can skip both callbacks.

## Finding repeated inputs

Batches shorter than eight go straight through nested maps. Larger batches
use blocks of up to 4096 items. Without a previous input index, a block of
at least 64 items gets a small sample. It includes a prefix of length s,
positions at multiples of s, their next neighbors and the final position.
The spacing s is a power of two near the square root of the block length.

For any positive gap d shorter than the block, take the first multiple of
s at or above d, capped at the last index. Call this index j. Both j and
j minus d are sampled because the latter lies in the prefix. Consequently
any exact period shorter than the block puts a duplicate in the sample.
The adjacent pairs also help spot runs that start later. Irregular repeats
can escape the sample, in which case each input still gets prepared.

Only a block of one exact eligible type can use an input index. The code
checks types before hashing sampled or full inputs. An ordered dictionary
keeps the first occurrence of each key. After evaluation, itemgetter restores
input order, or tuple repetition fills a uniform block. A later block can
reuse the whole dictionary. A missing key discards the gather before any
callback runs for that block.

## Keeping callbacks in order

The map iterator pulls one preparation at a time. Its finish is resolved
before the next pull, even on a stream of unique inputs. A second dictionary
stores answers for one exact intermediate type at a time. Switching between
int, str and bytes clears it, as does adding a new key to a full dictionary.
Other types bypass this lookup. A private sentinel distinguishes missing
keys from all returned values. Only the input gather handles KeyError.
A short map result or an explicit StopIteration from finish raises RuntimeError.

Both indexes are local to the call and each holds at most 4096 keys.
Block temporaries are bounded and the output grows with input length.
Cheap callbacks, distinct intermediates, changing types and dense hash
collisions can make indexing cost more than it saves. Reuse requires pure
deterministic callbacks and interchangeable values of each eligible type.
