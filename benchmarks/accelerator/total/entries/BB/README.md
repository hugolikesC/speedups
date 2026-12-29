# Bulk lookup at two stages

Both stages require total callbacks and homogeneous primitive keys. For raw and prepared keys separately, a prefix and evenly spaced positions sample roughly twice the square root of the batch size. Few repeats favor direct mapping. Otherwise a dictionary groups equal keys for bulk evaluation with `map`, `zip` and `update`.

If the sample contains many duplicates, the mapper first computes answers for its distinct keys. One `itemgetter` call retrieves every position in order. If a key is absent, only unseen keys receive work before a second lookup. Large immutable results can share storage without being hashed.

With ordinary hashing, expected work grows linearly. Holding prepared values and tables takes linear auxiliary space.

For a counterexample with 4,096 positions, use the index at positions 0 through 63 and at multiples of 64. Use zero elsewhere. With identity preparation both samples miss the repetition, even if finishing zero is expensive.
