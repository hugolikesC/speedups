# Counting tree joins one key at a time

The first request for a child indexes its rows by the incoming join column. A leaf stores just the weights. The first lookup of each populated bucket replaces it with a count and a weighted total, computed recursively when necessary. Each child has its own index, so equal keys at different depths remain independent. All indexes expire with the call.

Fixing a parent row makes the child choices independent. Their counts multiply. By distributivity, their weighted totals also multiply, along with the parent weight. Adding across rows preserves duplicates and cancellations. Only a zero count rules out a row. The root groups surviving contributions and sorts the labels.

Smaller tables are tried first, which can leave entire branches untouched. Even one lookup requires scanning a child table and storing buckets for unused keys. Memory can grow with all indexed rows. Large products require arbitrary-precision arithmetic.
