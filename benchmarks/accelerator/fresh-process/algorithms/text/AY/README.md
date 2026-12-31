# Counting overlapping byte words

A word of length m fits when its exclusive end exceeds l + m - 1 and is at most r. Subtracting cumulative counts at those boundaries gives the answer. Identical requests share one calculation.

An Aho-Corasick trie uses failure links to preserve overlaps and output links to report matching suffixes. With complete words, repeated visits to a state between boundaries can contribute its whole output chain together. After a gap with no open requests, only the last 63 bytes before the next boundary can matter.

To limit trie size, long words can share a fixed-width suffix. Each hit requires an exact dictionary check on the original bytes for each longer length present. Common suffixes with many lengths can make this expensive.

Short or sparse requests try native searches first. Storage grows linearly with the requests and trie size. Sorting boundaries adds setup work.
