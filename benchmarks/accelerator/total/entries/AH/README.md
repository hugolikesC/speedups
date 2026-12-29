# Reusing adjacent keys in two stages

The mapper samples both ends, with each sample about the square root of the sequence length. This gives larger jobs more chances to reveal repeats. Prepared samples supply actual results, so the middle can stream through once. Preparing the end early requires pure, total callbacks.

For clustered inputs the loop prepares only when the raw key changes. It calls the final function only when the prepared key also changes. If distinct inputs produce clustered intermediate values, the same loop can operate on those values. Scattered repeats favor an ordered dictionary, with results gathered back into input order. Distinct samples favor ordinary maps.

Adjacent runs need only the previous keys and answer. Dictionaries may need linear space. If only the first and last items match in an otherwise distinct batch, one repeat can trigger a full dictionary to save one calculation.
