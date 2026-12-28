# Sharing post results across source keys

The processor evaluates each missing source key once per frame. Its source cache holds only the final integer for each key. A separate dictionary can share the second stage across unrelated keys, even after their input fields change.

## Choosing when to share

For a batch of at least 32 fresh scores, sample at a stride of `isqrt(batch_size) // 2`. Use the dictionary for the full batch if the sample contains at least two repeats or if the number of distinct sample values already cached reaches one eighth of the sample length. A lookup miss computes and stores the exact post result. Otherwise apply the post function directly to the whole batch and admit only the sample when capacity allows.

For example, the cold 128-key check takes 26 samples. On the injective input it admits those 26 values with capacity 256. On the five-value input it admits all five values, so only five post evaluations are needed for 128 different keys. Sampling affects how often a pure calculation runs. Every lookup still requires exact integer equality.

For smaller repairs, count actual reuse across at least 16 probed scores. Below one hit in eight, bypass lookup for up to 48 subsequent scores from small repairs. A large batch makes its own decision. When the post dictionary overflows, keep the newest insertions up to half capacity rounded up. Capacity zero discards all entries and carries no sampling history.

## Changes and positions

Each retained watched key records its distinct reads. A reverse index finds keys affected by real replacements. Unchanged reads imply the same deterministic execution path. Invalidation removes every old edge, and evaluation records the new path even if the answer stays equal. Excess keys in a large request use direct field reads and temporary storage. If all positions are distinct misses, evaluation in input order avoids a second lookup pass.

For an identical retained frame, equal repaired values preserve the reply. A ranked reply also survives if all changed values stay strictly below its old cutoff. Ties at the cutoff require care. Even after edits, the old cutoff can partition current positions. Sort positions strictly above it stably by descending value. If necessary, fill remaining slots from equal values in increasing position order. If too few positions qualify, sort the entire frame. The partition is used for small selections, with a separate first-maximum path for one winner.

## Costs and limits

With capacity C, F fields and E recorded key-to-field edges, persistent storage is O(C + F + E), counting integers as units. E can reach C times F. Temporary space for n positions is O(n + C + F) beyond retained data. Work includes changes, traversed edges, callbacks and normally a linear scan. Eviction can scan C entries and remove their edges. Ranking can cost O(n log n). Integer size and hash collisions affect dictionary costs. Even checking frame equality can scan every position.

The sampling decision can transfer independently to a runtime that batches score misses. For large batches the direct path selects about twice the square root of the batch size for raw score lookups. Regular spacing can miss periodic reuse. A shift toward heavy reuse during bypass, frequent evictions, cheap callbacks or a poor ranking cutoff can make the extra bookkeeping unhelpful. The thresholds are heuristics.
