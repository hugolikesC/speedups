# Replaying verified periods

For up to eight items, the mapper handles singletons, constant runs and alternating pairs without building a dictionary. Two different records can still prepare to the same key and share one final calculation.

For larger jobs, each stage samples about the square root of its input length from each end. Distinct samples favor direct mapping. Otherwise the number of distinct sampled keys suggests a period. The mapper checks every overlapping position before repeating results, including a partial last cycle. Irregular repeats use a dictionary in first occurrence order. Expanding the second stage before the first restores every output position.

This can save expensive calls on recurring keys. Sixteen distinct keys at each end of a 256-item batch can conceal 224 identical middle keys. Both stages can miss that reuse, and materializing intermediate values adds linear storage.
