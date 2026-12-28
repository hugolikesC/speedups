# Map repeated regions with a bounded lookup

Short tuples go straight through map. For longer jobs a type check covers the entire tuple before any key operations. Only exact integers, strings or bytes of one type qualify. A late boolean, subclass or other exception to that rule sends every position through the direct path. Each callback batch has a known input length. A shortened map result signals StopIteration and raises RuntimeError.

## Building a group

A job of up to 4096 positions fits in one group. Larger jobs use groups of 2048. Each group first emits the longest prefix already in the lookup. An ordered dictionary collects distinct keys from the remaining positions. Removing known keys from that order leaves exactly the first occurrences that need a call. Callback errors propagate outside the handler for missing keys.

When every remaining position needs a call, those results already have the right order. The lookup retains that whole new group only if the next group starts with one of its keys. A region of fresh inputs therefore leaves later groups free to discover repetition. Otherwise the new results join the lookup and the original keys restore position order.

A constant group repeats one result. For an integer group with at least 16 positions per distinct key, the implementation also checks whether every distinct key and result is a plain integer from 0 through 255. In that case byte translation expands the group. False and integer subclasses take the ordinary lookup path so their types survive.

## Costs and limits

The reusable table holds at most 4096 keys. On overflow it keeps just the entries needed in the current group before adding the misses. Temporary keys and results are bounded by the group size. The output takes linear space, including a temporary list for multiple groups. With ordinary hashing, work outside the callback is linear in the input length.

Long repeated regions can use earlier results. Cheap functions on fresh inputs still pay for checking types and collecting keys. Sparse recurrences can miss the retention rule or follow an eviction. Hash collisions can increase lookup work. The size thresholds are heuristics.
