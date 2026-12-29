# Reusing repeated blocks at both stages

For each stage of a substantial batch, take the first `w` keys and every
`w`th key thereafter, where `w` is the integer square root of the length.
This sample spans every distance up to half the batch. Round each distance
up to a multiple of `w` and the difference lies in the prefix.

The first sampled duplicate suggests a period. Verify the entire sequence
before repeating answer references, including a partial final block.
Otherwise, group by dictionary and restore order by lookup. This can save
large immutable allocations even for cheap callbacks.

Distinct samples skip grouping. Distinct workloads still pay for sampling
and storing prepared values. With 1,024 unique inputs, preparation could
return a different key at each of the 63 sampled positions and one common
key everywhere else. The finisher would then process that common key 961
times.
