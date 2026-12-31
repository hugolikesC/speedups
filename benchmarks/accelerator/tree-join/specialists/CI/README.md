# Paint inspection totals by spray booth

The five tables use fixed join columns. Build a panel dictionary from the shorter of the shade and gloss tables. Each entry records a count and signed weight sum for each instrument. Readings of the other instrument can contribute only at existing keys.

A second dictionary groups wet samples by batch. Each panel with both kinds of readings contributes their count product and its own weight times the product of their sums. Add these contributions to the corresponding sample entry. Each batch row combines the two summaries and contributes to its booth.

Distributivity accounts for every physical combination, including duplicates. Only counts determine whether a booth appears. Cancellation can leave a zero total. The dictionaries handle arbitrary signed keys and row order. They require space for distinct keys, and the final booth labels require sorting. Other join structures need a different plan.
