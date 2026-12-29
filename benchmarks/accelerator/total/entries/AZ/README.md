# Fold runs before dictionary lookup

Each stage counts the middle key. A constant stage needs one answer. A proposed cycle must reproduce the entire tuple before the mapper uses its prefix. For tight clusters, the mapper records one key and length per run, abandoning compression if runs become too short.

When enough keys repeat, `dict.fromkeys` preserves first occurrence order. A bulk update pairs keys with answers. Dictionary lookups and run or cycle expansion restore positions in reverse stage order. Only keys need to be hashable.

This requires total, independent functions and one exact primitive key type per stage. Storage is linear, as is expected work with ordinary hashing and bounded key and callback costs.

For `A B A B X A B A B`, the unique midpoint and differing outer pairs suppress grouping. With identity preparation, even a costly finish repeats. Distinct inputs also incur extra scans.
