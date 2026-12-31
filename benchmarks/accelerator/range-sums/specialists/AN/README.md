# Counting lead lengths by the gaps between positions

The gallery has n tiers. A lamp at position l in row r on tier t satisfies 0 ≤ l ≤ r ≤ t < n. For a nonempty display, record four gaps given by l, r − l, t − r and n − 1 − t. Each ordered split of n − 1 into four nonnegative integers identifies exactly one lamp.

There are n(n + 1)(n + 2)/6 such splits. Permuting the gaps preserves the set of splits, so each gap accounts for one quarter of their combined length. The tier index includes three gaps, the row index two and the lamp index one.

The specialist reads the allowance and three spacings from the gallery expression. It combines their contributions before dividing exactly by 24. The leading factor n also gives zero for an empty display. The number of operations stays fixed, although larger integers cost more to multiply. Other bounds or expression layouts require a different derivation.
