# Reuse adjacent and scattered results

The method samples about the square root of the batch size at each end. Frequent duplicate inputs trigger a table of complete answers and another for shared final calculations. Otherwise it prepares the ends once, streams the middle and rejoins them in order. Both callbacks must be total because the ends can run first.

Nearly distinct prepared samples select direct mapping. For long runs, groupby compares successive prepared keys. One final calculation per distinct key supplies every matching position.

For scattered repeats, the method first tries a lookup table of sampled keys if there are few distinct ones. An unseen key triggers one pass to find the missing entries and a retry using saved answers. Space is linear.

Unique ends can hide a long middle with one repeated key. Direct mapping then repeats even an expensive final calculation.
