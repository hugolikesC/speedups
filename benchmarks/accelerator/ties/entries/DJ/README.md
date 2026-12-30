# Sorting distinct primary keys

Two rows need a direct comparison. For one result, a running winner needs a secondary key only when another row ties its primary key. Strict comparisons keep the earlier winner on a complete tie.

For larger rankings, a dictionary maps each primary key to a row. If all keys are distinct, sorting those keys gives the exact order without any secondary calls. If all primary keys match, only the secondary sort matters.

With mixed ties, two stable sorts reorder input positions, first by secondary key and then by primary key. This preserves every occurrence, including ties across the cutoff. Even one duplicate triggers both sorts and all secondary calls. The dictionary takes extra space and can suffer from hash collisions.
