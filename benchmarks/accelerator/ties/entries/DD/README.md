# Count distinct keys while grouping ties

Record the first position of each primary key. A second occurrence starts a list containing both rows. Later matches join in input order. Unique keys need no list or secondary call.

Ten requested rows can span at most ten distinct primary keys. Take the smallest such keys, then order the tied groups by secondary key until the result is full. Consider the entire group at the cutoff. Stable selection preserves input order on complete ties.

For one item, take the minimum. For other prefixes shorter than one eighth of the available items, use a heap. Sort larger selections. Hash collisions, storage for ties and the cost of importing the heap module can outweigh savings.
