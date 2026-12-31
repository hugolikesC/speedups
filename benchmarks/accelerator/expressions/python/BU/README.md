# Grouped formula sums at requested keys

Each parent sends the distinct keys on its remaining rows to a child. Remove child rows matching no requested key. Process descendants before assigning result buckets. A failed lookup removes that parent row from later requests.

Equality uses shared keys. For `!=`, subtract the matching bucket from the total. Independent choices need one total. For ordered comparisons, sort the requested keys unless fewer child rows remain. In that case sort distinct child values instead. Binary search locates the boundaries. Consecutive parent keys accepting exactly the same child rows share one prefix sum. Reversing the traversal handles upper tails.

Expand the formula into signed monomials. Multiply fields from the same row together. Given that row, child choices are independent, so their sums multiply. An absent factor contributes its matching count. Compute counts separately so cancellation preserves groups. Reuse each repeated subtree monomial until its final consumer. Combine up to eight unit-coefficient streams before grouping at the root.

Let N count input rows plus parent rows once per edge, T count distributed terms plus one, and F count formula nodes. Expected work is O(F T + N (log N + T)) with ordinary hashing and unit-cost arithmetic. Space is O(F T + N T). Distinct keys limit sharing, wide formulas repeat scans and large integers raise arithmetic costs.
