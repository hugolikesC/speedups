# Two sign placements on a gallery trail

Choose three exhibits in wall order. Each sign can use one of c clips or one of h hooks per gap on its leg. Selecting a gap splits the intervening exhibits into two ordered groups, either possibly empty. The counts for zero, one specified or two selected gaps are C(n, 3), C(n + 1, 4) and C(n + 2, 5). Weight these by c², 2ch and h². Factoring out n(n − 1)(n − 2)/120 gives the bracket used in Solve.

For up to four hooks and two clips, the numerator fits in 64 bits through 3,500 exhibits. At 10¹² exhibits it stays below 1.61 × 10⁶¹. Four words suffice for exact products and division. Work is constant within these limits.

The tests enumerate small galleries and independently count larger ones by marking exhibits preceding later hooks.
