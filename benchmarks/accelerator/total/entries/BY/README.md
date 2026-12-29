# Bulk lookup for repeated keys

A uniform input needs one calculation. Otherwise, a sample can select
one large batch for a small set of keys. The alternative reconsiders
reuse every 2,048 records.

Each stage has a local dictionary. A single `itemgetter` call can return
an entire known block. On a miss, a prefix and two disjoint strides
guide the choice. Apparently fresh blocks pass through directly. For
a small sampled set, the algorithm fills missing sample entries and
retries the lookup. If that fails, it groups the whole block and solves
only absent keys. Pure, total callbacks permit this order.

Repeated prepared values can save work even with distinct inputs.
Sampling can mislead. With `abs` followed by `int`, sixteen zeros and
then 2,032 distinct positive integers trigger a 2,033-entry input table
to save just 15 calls per stage.
