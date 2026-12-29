# Expanding blocks with at most two runs

Small batches use nested maps. Larger batches sample neighboring pairs at
intervals near the square root of the batch length. Repeated inputs suggest
caching the combined result and sharing finish calls across distinct inputs.
Otherwise the same decision applies to the prepared tuple. Caches expire
with the call.

For nonuniform batches of 256 or more, the method checks blocks of 64 when
at least three quarters of sampled triples agree at offsets 0, 1 and 16.
The first occurrence of the last key marks a
possible split. Its count must fill the entire suffix. The first key must
account for every earlier position. Verified runs expand by tuple repetition,
saving lookups inside clusters. Other blocks use cached mapping.

A sequence starting 0, 0, 2, 3 and continuing with distinct integers puts
its only repeat in the sample. Two nearly full caches can cost more than
the two saved calls.
