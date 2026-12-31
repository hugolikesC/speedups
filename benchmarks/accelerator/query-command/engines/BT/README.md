# Sharing join indexes across checked integer terms

The kernel expands the formula into signed products, substitutes matching
parent fields for child equality keys and combines like terms. Each edge
assigns ranks to the parent keys once. Equality uses the matching bucket.
An ordered comparison assigns each child row to its first qualifying rank,
then a prefix sum supplies all later ranks. Exclusion subtracts the matching
bucket from the total. If the total overflows, separate left and right sums
can still recover each complement.

The initial counts prune impossible rows. For each product, fields of one
physical row multiply together. Fixing that row makes child choices
independent, so their sums multiply. Unchanged subtrees reuse their last
answers. Duplicate rows remain separate choices.

Storage grows linearly with input rows for the bounded tree. Sorting and
repeated scans can dominate small jobs. Checked signed arithmetic returns
a failure flag on unsupported intermediate magnitudes. Later cancellation
can make the final sum fit even when the caller needs the exact fallback.
