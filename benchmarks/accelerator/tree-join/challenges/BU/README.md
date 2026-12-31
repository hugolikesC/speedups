# Empty tables anywhere in a join tree

A complete match needs one row from every table. An empty table rules out every match, even when all remaining keys agree. These cases put empty tables at every index from zero through eleven across several trees. Reversing the siblings tests whether a later child can overwrite an earlier failure. The chain loses an interior table, while a populated path loses all seven side branches.

The final two cases differ only at the last leaf. One zero-weight row restores 3,072 matches across two groups. Both totals are zero. The checker also fills each empty table with one matching unit-weight row and verifies the resulting counts and sums.
