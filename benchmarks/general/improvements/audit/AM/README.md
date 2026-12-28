# Sharing walk destinations after paths merge

Several workflows can enter the same review stage from different starting states. Once they meet, they have the same future under an immutable transition map. Indexing each origin separately can store that future many times. The same issue appears when different views of a document enter a common chain of formatting rules.

## A shared first successor

For each positive walk from a start vertex, read the first successor s. For one step return s. A fixed point can also return immediately. Otherwise keep a row keyed by the version and s. Entry zero is s and each later entry follows the transition from the preceding one. Extend the row only to the requested length and read entry t − 1 for a walk of t steps. Zero steps return the original vertex.

By induction, entry j is exactly j transitions past s. The originating edge accounts for the remaining step. This works on cycles and on routes that eventually stop moving. Neither the order of queries nor the choice of original vertex matters once s and the remaining length are known. The version must be part of the key because matching vertex numbers across versions need not have matching successors.

The demonstration uses 2,048 vertices. Starts 0 through 111 all go to vertex 112, followed by a chain. In three passes, start i receives requests of lengths 128 + i, 128 − i and 255. Every pair of initial requests totals 256 steps, so the proposed per-origin rule builds a complete path on the second request. The total charge stays below the threshold of 30 times the vertex count for a dense table.

| Method | Transition reads | Cached path destinations |
| --- | ---: | ---: |
| Direct traversal | 57,232 | 0 |
| Per-origin coverage | 49,112 | 28,672 |
| Shared first successor | 590 | 255 |
| Share from the second use | 717 | 255 |

Direct traversal uses 112 times 511 links. Per-origin coverage spends 20,552 links on the first pass and 112 times 255 on construction. Sharing costs one initial link per request plus 254 links extending the row. Waiting until a successor appears twice costs another 127 links on the first request. The test counts integer subscripts on the transition tuple in a separate replay. Destination counts describe list entries, excluding dictionary slots, spare list capacity, replies and object headers. The counts give no elapsed-time comparison.

**When sharing loses.** On a ring of the same size, give the 112 starts one request each for 255 steps. The successors are distinct. All four methods read 28,560 transitions. Immediate sharing stores 28,560 destinations while per-origin coverage retains just counters. The second-use variant keeps one marker per successor and allocates no destination rows. A further safeguard would be a budget on total destination slots. Even the second-use rule can overspend when many successors each appear exactly twice. A first-successor key also misses paths that join farther downstream.

## A separate limit on interval sums

A local prefix may pull an unusually large integer into the index even when every requested sum is small. In the test, a 1,024-entry array contains ones except at index 128, which contains a 32,768-bit positive integer. The first request covers [256, 512). The next covers [257, 511). The first scan earns 512 units of credit. Centering the partial index on the second request therefore copies [128, 640). All sixteen initial requests exclude index 128.

The test records the two actual slices and reconstructs the same prefix to count significant bits. All 512 nonempty prefix values are distinct and have 32,768 bits each. That is 16,777,216 significant bits, or two mebibytes before object and container overhead. With a region of length m and an initial outlier of L bits, the prefix can require at least m times L bits. An entry-count bound alone misses this cost. The original bounded-cost integer assumption matters here.

The demonstration stores an ordinary prefix with values above 63 bits in magnitude replaced by zero. It also keeps sorted offsets of those values. Two binary searches find the exceptional entries inside each requested interval. Adding those original entries back gives the exact sum, including at either boundary. The small prefix has 4,097 significant bits in this example and the separate list has one offset. The original version still owns the large integer. This is useful for exact accounting over mixed scales. With many exceptional entries, the extra searches and repeated additions can outweigh the saving.

## Verification

Run `audit.py` with Python 3.10 or later and the inspected `trial.py` and `improved.py` as its two positional arguments in that order. The audit checks plain tuples first. It compares both methods with explicit addition, backward suffix searches and repeated scalar transitions. It checks the outer tuple, every value, exact integer or Boolean types and order. Earlier results are checked again after subsequent calls.

The small cases enumerate every tuple of length zero through five over three signed values, every valid interval, every suffix with present and absent codes, and every successor function on one through four vertices at ten walk lengths for every start. Separate cases exercise all 256 walk lengths around the byte-table boundary, version collections above the sparse-storage cutoff, empty inputs, changing regions, large values, cancellations and reversed request order. The counting replays are separate from the plain-input comparisons. The proposed changes are local demonstrations and do not modify either reviewed implementation.

Both reviewed methods matched all 55,717 replies across 26 jobs, including the later checks on retained answers. Both sharing variants matched the reference on every walk job. The split prefix passed the outlier boundary checks and all intervals on a short array with large positive and negative entries.
