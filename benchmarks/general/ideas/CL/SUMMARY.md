# Learning cache keys from the fields a function reads

A monitoring panel shows the longest run of samples above a threshold. Each row supplies a panel ID, a channel selector and two stream IDs. When the left stream is active, changing the right ID leaves the answer unchanged. A cache key with both IDs misses this reuse. A key with only the left ID risks a wrong answer if the selector changes.

Separate the calculation from the code that attaches the panel ID. Read the selector, then the chosen stream ID. The wrapper in `experiment.py` learns those dependencies at runtime. The caller pairs each ID with the result in input order.

## Why a cache hit is safe

The cache starts empty. On a miss, the function runs once. A proxy forwards each indexed read to the row and records its position, including repeated reads. The wrapper builds a field extractor for each new sequence of positions. It uses the extractor to read the values again and stores the result under that key in a dictionary for the sequence.

For a later row, the wrapper tries the stored extractors, oldest first. A hit means that every value observed in the earlier execution matches. Matching the first read forces the same next decision. By induction, the entire computation follows the same path, even if earlier values determine which field to read next. The dictionary checks key equality when hashes collide.

The function must be deterministic and access rows only by integer index. Rows are fixed-width tuples of bounded built-in integers. Every stored index must be valid even on rows that would take another branch. Calls are sequential and cannot reenter the wrapper, raise exceptions, retain the row or cause side effects. Results are integers, None or immutable tuples of these, all bounded in size. All code must ignore object identity. Other inputs must stay fixed. Rebuild the cache when a rate table or stream changes.

## What the cache costs

Up to two read sequences share a budget of 64 results. A third sequence displaces the oldest table. When space runs out, the largest table loses its oldest result. The wrapper declines to store a trace longer than eight reads, although it forwards every read on that miss. After 32 consecutive misses, it runs the next 96 calls directly. This pause can skip a period of reuse. Occasional hits can also keep probing active on mostly unique inputs.

## Observations from synthetic records

Each test used 512 rows and compared complete ordered outputs with direct execution. The panel calculation ran 16 times with learned keys and 512 times with a 64-entry cache keyed by every field except the ID. The corresponding sample visits were 1,536 and 49,152. A handwritten key using the selector and chosen stream also needed only 16 calls. The two learned extractors read 1,546 fields for 773 probes.

For shipping quotes, the wrapper checked 1,024 rate offers against 32,768 in a direct scan. To break even, the 496 avoided calls must cover 512 wrapper calls, 511 probes and 16 traces with 32 forwarded reads and 32 more reads for insertion. Greedy line wrapping took 12 calls versus 512 directly. In both cases, simply dropping the ID from the key matched the learned call count.

Cycling through three read sequences evicted 126 tables. All 512 calls ran. A handwritten key needed three. Even a hit can cost more than a cheap addition. These counts depend on the inputs.

## Extending the idea to thresholds

The batch tests in `trial.py` sort distinct integer limits. A scan sees its limit only by asking whether it meets a threshold. Increasing the limit preserves every successful comparison. Until the smallest failed threshold, every decision stays the same, so nearby queries can share the answer. The wrapper restores the original order and duplicates.

The tests wrap boxes at preview widths, thin map trails at different distances and replay work queues at candidate capacities. An adverse layout spreads widths across many line breaks to challenge reuse.
