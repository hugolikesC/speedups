# Grouping a tree join with semijoins

Each subtree reports a count and a signed weight sum per key shared with its parent. For a fixed parent row, the child choices are independent. Their counts multiply. Distributing the product over their sums gives the total weight after multiplication by the parent weight. Adding these pairs across parent rows preserves duplicates. A zero total still has a key whenever its count is positive.

Smaller subtrees go first by input row count. Siblings sharing a column restrict each other to surviving keys. A small parent can also send its keys to a large child. Up to 16 sampled rows guide early filtering and lookup order. Every rejection uses exact membership. Factors on the grouping column multiply once per surviving group.

Row counts can misjudge selectivity. Dense joins may pay for extra membership checks and temporary maps. Large products require arbitrary precision arithmetic. Sorting the final labels adds work when many groups survive.
