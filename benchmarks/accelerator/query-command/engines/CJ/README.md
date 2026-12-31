# Checked sums over a tree of tables

Try distributes the expression into at most 64 signed products and combines identical field powers. Each physical row multiplies its own fields by the matching sums from its children. This preserves duplicates and correlations between fields. Unfiltered children contribute a single multiplier.

Each edge gets one reusable plan. Equality uses bins keyed by parent values. Exclusion subtracts each bin from the total. Ordered comparisons sort distinct parent thresholds and place each child in its first eligible bin. Prefix sums then answer every parent. Uniform thresholds need only a filter. Each subtree retains its unweighted result and its latest weighted result within the call.

For P parent rows and C child rows, ordered setup takes O((P + C) log(P + 1)) work. Storage is linear in input rows. Each product can require another scan.

Without child factors, summing two-field products has magnitude at most 16,384 × 10¹². Larger operations use signed overflow checks. An overflowing intermediate requests wider arithmetic even when later cancellation could fit.
