# Detecting local repetition in a first batch

A list of distinct labels can end with a long run of repeated options. A single prefix can miss that change. This map checks small regions independently and keeps the direct route available throughout the job.

## Eligibility and detection

Short batches go directly to `map`. For larger batches, reuse requires that every element have the same exact built-in type, either `int`, `str` or `bytes`. The check uses type identity alone. A mixed tuple, subclass or unsupported type goes through the callback once per position in order, without comparing or hashing the input values.

For eligible input, each region contains at most 512 positions. Two bounded searches for a repeated value suggest a possible gap. They use equality, so looking for repetitions in fresh text does not require hashing each string. If every search misses and no adjacent blocks match, the callback runs through one ordinary map over the original tuple. On mixed traffic, stretches without evidence of repetition are evaluated in order.

## Exact reuse

An equal block immediately following another can copy the preceding replies, including a matching prefix for the last short block. Otherwise the possible period is checked by comparing the entire overlap at that gap. Equality implies every element after the first period equals the one a period before it. Repeating the first period's replies and taking a partial tail is therefore exact. A failed overlap check leaves the full region to process.

Within a region selected for reuse, the dictionary visits missing keys in first-occurrence order. A second lookup restores positions including duplicates. Equality resolves hash collisions. Values such as `None` and `False` are ordinary results. A map that stops short raises `RuntimeError` so a callback raising `StopIteration` cannot silently truncate a reply.

## Limits

The lookup is local to the call and is cleared before a region could grow it beyond 4096 distinct keys. Temporary key storage is bounded by a block. The output takes linear space. With ordinary hashing, work is linear in the item count plus the callbacks and the cost of comparing and hashing individual values.

A localized repetition can escape both searches. A single incidental match can trigger unnecessary grouping. Long common prefixes make text comparisons expensive. The type pass and probes are pure overhead on fully distinct data, especially with a cheap callback.

Run `python3 -B -bb check.py` to check changing traffic, irregular periods, unsupported inputs, callback order and error propagation.
