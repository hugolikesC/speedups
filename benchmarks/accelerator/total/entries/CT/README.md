# Finding long periods with sparse offsets

For n keys, let w be the integer square root of n. Sample offsets zero through w minus one and every positive multiple of w. For any period p up to n minus w, the first multiple of w at least p has a matching partner exactly p earlier in the prefix.

Matching pairs suggest gaps. One full shift comparison must confirm a period before the mapper repeats its answers and appends a partial cycle. For detected irregular repeats, an ordered dictionary groups keys if doing so removes at least one eighth of the positions. Prepared keys use the same strategy, sampling backward. With ordinary hashing, expected work and space are linear.

Give both samples distinct keys and all other positions one common key. With identity preparation, both stages miss the repetition. Storing prepared values can also hurt cheap, distinct jobs.
