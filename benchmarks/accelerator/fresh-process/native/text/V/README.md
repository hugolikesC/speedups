# Counting overlapping words at query boundaries

Small batches and windows with few possible starts use direct comparisons. For large dictionaries, a preliminary index records up to four positions per byte pair. If it covers every occurrence of a word’s first or last pair, checking those positions in full suffices.

The remaining words share an Aho-Corasick trie. Each byte contributes to the longest matching word. At query boundaries, pending counts follow output links to all shorter matching suffixes. This counts every match once per word, including overlaps, without storing individual hits.

A match of length m fits when its exclusive end exceeds l + m − 1 and is at most r. Subtracting cumulative counts at those boundaries gives the answer.

At the input limits, trie nodes occupy under 41 MiB. Only the root and nodes with at least nine children receive dense transition tables. Frequent boundaries can force repeated walks through 64 nested words.
