# Sharing large answers across blocks

Each block of up to 4096 items gets separate decisions for raw inputs and prepared keys. Distinct records that produce the same report key can share a single immutable answer.

Sampling covers both ends and uses neighboring strides in the two halves to reduce alignment with regular data. If the sample looks fresh, the method maps directly and retains a snapshot and sampled answers for later blocks. An exact block repeat can reuse the snapshot. Evidence of overlap triggers grouping. Only distinct missing keys need evaluation, and dictionary lookups restore every position. The method never hashes or compares final answers.

Storage is linear. For cheap functions with distinct keys, sampling and intermediate tuples add overhead. In one check, a repeated key falls entirely between sampled positions. The method makes 4096 finish calls for just 2144 distinct prepared keys.
