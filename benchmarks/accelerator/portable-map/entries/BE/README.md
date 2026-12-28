# Bounded reuse for a first batch

For fewer than 64 items the function maps directly. On longer inputs it first checks exact types across the tuple. A mismatch or an unsupported type takes the direct path, calling the function once per position in order. No input has been hashed or compared at that point.

For homogeneous plain integers, strings or bytes, a small sample covers both ends and evenly spaced positions in between. This lets repeated values late in the batch influence the decision. A distinct sample generally leads to a direct map. One exception favors reuse for batches longer than 256 when all sampled values are single bytes, since there are only 256 possible single-byte values. A uniform sample requires a full equality count before a single result can fill the entire output.

## Order and storage

On the reuse path, dictionary insertion order gives the order of first occurrences. Each missing key gets one calculation, and `itemgetter` gathers dictionary values in the original order, including repeated positions. Keys are compared by value. Membership tests allow both `None` and `False` as results.

A batch up to 4,096 items needs at most one table. Longer batches use blocks of 2,048. A block that finds every key in the retained table needs no new table. Otherwise the next table takes overlapping values from the old one and computes missing values in order. Even during replacement the two tables hold at most 4,096 entries combined. Blocks feed the output tuple incrementally.

A short result from the built-in map signals that a callback raised `StopIteration`. Both mapping and explicit calls report this as `RuntimeError`. Other callback exceptions propagate.

## Limits

The sample only chooses a strategy. It can miss periodic repetition or overstate reuse in changing regions. A key absent from the latest table may need another evaluation. Even on a fully distinct batch the type check and sample add work. Cheap callbacks can cost less than indexing and gathering their answers.
