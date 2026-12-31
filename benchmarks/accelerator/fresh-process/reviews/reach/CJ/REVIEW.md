# Equal frontier sizes hide a long traversal

I found no correctness defect by inspection of `native/reach/AS/candidate.rs`. Depth-first subtree membership proves reachability. Each prefix of complete blocks is closed under outgoing edges, so no path leads to a later block. A shared reverse and forward root joins two paths. These tests can avoid repeated searches. I checked the example in Python without running Rust.

An index links first to current pages and then to a circular archive of n pages. Each current page gets two queries, from the index and from an archived page. For n above two the index is the most frequent endpoint. Current pages finish before the archive in the forward forest. After the index, the reverse forest visits the lower-numbered archive before current pages. Neither order rejects archive queries. The endpoints occupy separate subtrees and the relevant roots differ.

Both frontiers offer one edge. Forward wins every tie, walking the cycle for each distinct miss. At n = 4096 that costs 512 × 4096 = 2,097,152 edge visits beyond setup. Searching backward takes 512 because only the index links to each target and nothing enters the index.

Alternating ties preserves correctness and limits these misses to two visits each. It can waste a reverse step just before forward exhaustion.
