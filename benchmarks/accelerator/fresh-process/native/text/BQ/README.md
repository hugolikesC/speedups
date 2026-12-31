# Counting overlapping words with a sparse failure tree

The solver checks short windows directly. If the remaining searches cover too few candidate starts to justify a shared scan, it checks those directly too. Otherwise it builds an Aho-Corasick trie breadth first from sorted, distinct words. Only the root has a byte table. Other states search sorted slices of existing edges.

Each state reports its longest matching word. Linking every word to its longest proper suffix in the dictionary forms a forest. A word ends at the current position exactly when the report lies in its subtree. An iterative traversal numbers each subtree consecutively, so one Fenwick update counts all matching suffixes. Isolated words use direct counters.

For length m, subtracting the count through exclusive end l + m − 1 from the count through r includes overlaps and excludes boundary crossings. Dense matches require no occurrence lists. Many distinct long words can still require substantial trie construction and storage.
