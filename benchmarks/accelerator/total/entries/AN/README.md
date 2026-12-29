# Finding repeated keys in three windows

Batches of up to 16 go straight through both functions. Larger batches
check three windows at the start, middle and end. Each spans the square
root of the batch size, rounded down. Fewer than two repeats favor direct
mapping. Iterators fill the gaps without preparing sampled records twice.
With distinct keys at both stages, extra storage scales with window width.

Raw duplicates can share both calls. Distinct records can share the final
call when their prepared keys match. A dictionary of frequently repeated
sample keys may cover the batch. A missed lookup triggers work only on
unseen keys. When coverage looks unlikely, grouping all keys costs linear
space.

Sampling can miss heavy reuse. In 1,024 distinct records, give the three
32-record windows distinct prepared keys. If every other record becomes
zero, both gaps repeat the same final calculation.
