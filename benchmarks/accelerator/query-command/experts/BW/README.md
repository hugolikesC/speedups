# Comparing heading density across folders

Each ordered pair from `sections` and `sections2` in different folders contributes `(h*m - n*k)²` for heading and line counts `(h,n)` and `(k,m)`. Sum each column’s squares and the within-row products. The full score is `X + Y - 2Z`, where X and Y multiply opposite square sums and Z multiplies the product sums. Subtract each shared folder’s score.

The shorter table determines the index. Compact label ranges use arrays and sparse labels use a map. Equal snapshots reuse groups and double the determinant. Ordered snapshots with equal contents need only folder runs. Expected time is linear in both lengths with space linear in the shorter one.

Each moment has magnitude at most 16,384 × 10¹². Summing `2|uv| ≤ u² + v²` gives `2|Z| ≤ X + Y`. When bit lengths certify X and Y below 2⁶¹, the score stays below 2⁶³. On self joins `0 ≤ Z ≤ X = Y`, so X below 2⁶² suffices. Folder deductions remove disjoint, nonnegative contributions. Wider calculations use `math/big`. Batched deductions flush before overflow.
