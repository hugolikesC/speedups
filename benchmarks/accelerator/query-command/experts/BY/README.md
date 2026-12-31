# Squared page length gaps for shared link targets

Each ordered pair of links to the same destination contributes the squared difference between source lengths. The square is symmetric, so the smaller table can supply the index. Each target stores a count n, a length sum S and a sum of squares Q. A matching length x contributes (nx − 2S)x + Q. Repeated rows count separately.

The index uses an array for compact target ranges and a map for sparse keys. If both sequences agree on targets and lengths, each row contributes against earlier rows before insertion. Doubling restores both orders. Diagonal terms vanish.

With at most 16,384 entries per group and absolute lengths at most one million, each contribution and its intermediates have magnitude at most 16,384 × 4 × 10¹². The signed accumulator transfers chunks to `big.Int` before overflow. Doubling also uses exact arithmetic.

Expected time is linear in total rows. Storage is linear in the smaller input.
