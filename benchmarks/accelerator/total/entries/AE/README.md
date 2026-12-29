# Reusing the last prepared key

Both stages are pure and total. Each stage uses one exact key type, int, str or bytes.

A uniform batch needs one result. Other short batches use nested maps. For larger batches, a prefix twice the integer square root of the batch size guides each decision. Two repeat occurrences among raw items trigger grouping in an ordered dictionary. Its answers expand back into input order.

The prepared prefix feeds the result directly. Long runs reuse the last answer without hashing until the key changes. A dictionary remembers earlier runs. Scattered repeats use a local cache. Few repeats select direct finishing. Storage is at most linear.

For 4,096 distinct inputs, 128 different initial prepared keys followed by 3,968 identical keys fool the sample. Every finish runs and sampling adds overhead.
