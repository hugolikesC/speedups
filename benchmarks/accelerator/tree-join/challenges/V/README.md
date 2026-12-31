# Which keys can become groups?

Only a matching root row supplies an output label. Two child tables can agree on a key absent from that root, even when each separately matches a different root row. Checking the range of root labels can also admit a missing value between two valid ones.

Filtering every table by the root labels creates the opposite error. A child can use a new key to find its own children. Two branches may need entirely different keys in the same column.

The final pair adds one root row for −5. It admits 3,375 combinations while leaving both existing groups unchanged.
