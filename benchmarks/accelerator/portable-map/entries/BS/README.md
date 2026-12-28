# First-batch mapping over changing runs

A sequence can start with distinct labels, repeat a few labels for a long
stretch and then change again. This mapper makes a fresh decision for each
block of up to 256 positions. A distinct prefix cannot disable reuse for
the rest of the job.

## When reuse is legal

Fewer than 32 inputs go straight to the callback. For longer batches, the
mapper checks the first, last and middle types for early rejection, then
checks every exact type before comparing any keys. All must be the same
plain integer, text or byte string type. Type identity avoids even a custom
class's equality operator. Any rejection sends the entire tuple through
ordinary map in input order, with no comparison or hashing of the keys.

## How a block is handled

A few equal positions suggest a uniform stretch. A full count proves it.
For a uniform input the mapper repeats one result. A uniform block can
also use the preceding result when the same value crosses a block boundary.

For other blocks with at least 32 entries, the mapper samples eight keys
at each end and eight around the middle. At most 21 distinct values in
this sample selects a least recently used cache, created on first demand
and shared by the selected blocks of this job. Otherwise the block runs
directly. Sampling never invokes the callback. Cache misses execute in
input order and hits require equal keys, including when hashes collide.
Results such as False and None require no special handling.

Python map can end early if the callback raises StopIteration. The number
of results must equal the number of positions consumed by a complete
block. The mapper checks this before continuing and raises RuntimeError
on a short result. Other computation errors propagate.

## Costs and limits

The type pass takes linear work and constant space. The cache holds at
most 4096 keys and their results. Temporary input slices and samples are
bounded by the block size. The output buffer and final tuple scale with
the number of positions. No table survives a call.

Long runs can avoid many callback calls. Uneven bursts can fall between
samples or make an otherwise distinct block look repetitive. Very cheap
callbacks, expensive string hashes and a changing set of popular keys
can make the extra checks and cache maintenance outweigh the work saved.
