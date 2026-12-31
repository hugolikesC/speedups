# Summing products one table at a time

Fold literals and fields from single-row tables first. Flatten products and sort their factors by source. Inside a product, keep sums involving one table intact. Distribute over sums mixing tables and collect equal terms with their signed coefficients.

For each table, group terms that need the same local product. Multiply all its factors along the same row before summing. This preserves correlations and counts duplicate rows separately. Every remaining choice from other tables can pair with every local row, so distributivity allows that one sum to replace the local product in every matching term. A missing factor contributes the table length. An empty table gives zero.

Repeated factors use integer powers. At most three frequently reused powers or compound factors retain a vector of row values until the current table is done. Many distinct products can still require many scans. On small inputs the cost of sorting factors and planning reuse can dominate.
