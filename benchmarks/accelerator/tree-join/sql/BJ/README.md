# SQLite control for grouped tree joins

The query builder names tables by position and chooses columns from the fixed schema. Each inner join adds one child after its parent. For each partial choice of rows, the join extends it once for every child row with a matching key. Repeating this step produces every valid combination with its original multiplicity.

Grouping by the requested root column keeps every label with a match. `COUNT(*)` includes choices with zero weight. `SUM` adds the products of the selected weights, so cancellation leaves a group present. The statement orders labels by ascending integer value.

SQLite chooses the join plan. Large numbers of matching combinations can make aggregation costly. This control requires every intermediate product, running sum and count to fit a signed 64-bit integer. Tests compare an in-memory database with exhaustive enumeration, including 4,096 matching combinations across twelve tables.
