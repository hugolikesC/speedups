# Expanding runs of repeated keys

Batches below 32 items use direct mapping. For larger batches, three input slices guide the choice. When raw keys repeat often, local caches share both stages. Otherwise a prefix of required preparations determines whether to share finishes or continue with direct mapping. All sampled results contribute to the answer.

For clustered keys, a repeat iterator supplies each run from one answer. The final tuple is built once. When prepared values cluster, the method discards the initial run and infers its length from the remaining count. A uniform stream needs no full intermediate tuple. If runs become short, ordinary cached mapping handles the rest.

Sampling can miss a change. For 10,000 distinct inputs, suppose the first 192 prepared keys differ and the remaining 9,808 are identical. The direct path still calls finish 10,000 times. The opposite pattern can allocate a large cache with few hits.
