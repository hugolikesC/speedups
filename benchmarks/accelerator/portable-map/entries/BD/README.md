# Switching between direct mapping and a shared lookup

A batch might start with distinct package labels, continue with repeated
byte codes for shelves and end with distinct labels again. The decision
to share work is local to each block. A block of distinct values cannot
disable reuse for the rest of the job.

Short batches go directly to map. For longer batches a type scan must
establish that every input has the same exact built-in type among int,
str and bytes. A failed check sends the entire batch through map without
comparing or hashing any input.

## Choosing a route

With an empty lookup, a large block gets a cheap test for repetition.
If a strided sample is distinct and the first item occurs only once,
the block goes directly to map. With a warm lookup the runner can try
to read a whole block from the dictionary. A missing key discards the
attempt before any callbacks have run for that block.

Otherwise the runner collects distinct keys in first-occurrence order.
If more than three quarters of positions would require new evaluations,
it maps directly and drops the old lookup. Otherwise it computes each
missing answer once and gathers all positions with dictionary lookups.
Repeated byte strings serve directly as keys, without decoding or making
a wrapper per position. The next block shrinks from 1024 to 512 positions
after a route change, then grows again when the route stays stable.

## Correctness and costs

A pure callback gives interchangeable answers for equal values of the
same supported type. Dictionary equality resolves hash collisions. Key
membership determines misses, so None and False are ordinary answers.
Direct mapping checks the result length because a callback raising
StopIteration can end map early. Both routes report that error as
RuntimeError. Other callback exceptions propagate.

The lookup retains at most 3072 keys. Before an insertion would exceed
that limit, it keeps only hits from the current block. Together with the
block, at most 4096 different input keys are needed. The output occupies
linear space. No lookup survives the call.

The type scan, sampling and temporary tuples can outweigh savings for a
cheap callback. The sample can miss repeats between its positions, and
a late miss can waste an almost complete lookup pass. Colliding hashes
can make dictionary work expensive. A key dropped during compaction or
direct mapping may need evaluation again.
