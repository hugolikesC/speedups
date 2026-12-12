# Byte archives and exact queries

The program stores a finite ordered list of byte strings. Empty strings, duplicate records, zero bytes and arbitrary line endings have their usual byte values. There is no text normalization. All integers in the wire layouts below are unsigned little-endian 32-bit values, except for the four literal magic bytes. Each format ends in the CRC32 of every preceding byte. This checksum detects accidental damage. It provides no authenticity guarantee. The separate [front coding format](frontcode.md) has its own directory layout.

## PFX1 compressed radix tree

| Part | Contents |
|---|---|
| Header | PFX1, record count \(n\), node count \(m\) including root, edge byte count \(D\) |
| Nodes | \(m\) rows containing parent ID, cumulative edge end, cumulative terminal count, exclusive subtree end |
| Ordinals | \(n\) original zero-based record numbers in stable lexicographic order |
| Payload | Compressed edge labels concatenated in preorder |
| Trailer | CRC32 |

The exact stored size is \(20+16m+4n+D\) bytes. The root is node 0, with parent 0, edge end 0 and subtree end \(m\). Nonroot edges are nonempty. Siblings have distinct initial bytes in increasing order. Nonterminal nodes other than the root have at least two children. A terminal may also be internal. Preorder IDs make each subtree contiguous. Terminal counts include multiplicity and are accumulated in preorder. Duplicate ordinals for one word are strictly increasing and all groups together form a permutation of the input ordinals. The decoder verifies these conditions before returning the index.

### Why encoding and lookup are lossless

Starting with the stable sort, equal records occupy a single range. For any consecutive range, its longest common prefix is that of its first and last elements. All words with that prefix lie consecutively in lexicographic order. The encoder writes the new part of the prefix onto one edge. It records terminal ordinals, then partitions longer words by the next byte. Each recursive subrange therefore has the already emitted path as its known prefix. Induction gives the original word at each terminal. The implementation uses an explicit work stack so a long chain of prefix records does not consume Python recursion depth.

Every byte position along an edge corresponds to one distinct nonempty record prefix. Every such prefix reaches exactly one position because siblings have different initial bytes. Thus \(D\) is exactly the number of distinct nonempty prefixes, even if a word occurs many times. A prefix ending inside an edge selects the entire subtree below it. An exact lookup requires an edge boundary and selects only the terminal ordinals there. Returning results in input order may require sorting. Materializing one record walks parent IDs and joins labels along that path.

The reader retains the immutable archive and builds one inverse node ID per record and one ID per internal nonroot node. These arrays use four bytes per ID plus allocation overhead. The preorder validation stack grows with the deepest path. On big-endian machines the 32-bit views also need converted storage. The builder sorts input references in memory. Comparing strings with a long common beginning can be expensive even when the final archive is small.

### Substring filtering

For short keys, a native byte search scans the concatenated payload for matches contained within a single edge. A match reaching the wrong side of a payload boundary is discarded. Its existence gives no evidence of physical adjacency in the original records. The remaining possibility is a match beginning in an internal edge and extending into a descendant. For each proper suffix of that edge shorter than the key, the search checks whether it equals a key prefix and descends with any remaining bytes. Every actual occurrence is covered by one of these cases. Sorting and merging the selected ordinal ranges prevents duplicate results.

A needle longer than 64 bytes in a branching index uses the [Knuth–Morris–Pratt implementation](prefix.py). Each child inherits the matched length at its parent. When an edge completes a match, every descendant contains the same match and the entire subtree can be skipped. This avoids trying a long list of nearly equal overlapping suffixes. Empty needles select all records. Longer needles than the longest record select none.

## SGR1 straight-line grammar

| Part | Contents |
|---|---|
| Header | SGR1, record count \(n\), node count \(m\) excluding empty, literal byte count \(D\) |
| Nodes | \(m\) pairs of words with IDs 1 through \(m\) |
| Roots | \(n\) node IDs in input order, with 0 denoting the empty string |
| Payload | Concatenated bytes of the literal nodes |
| Trailer | CRC32 |

The exact size is \(20+8m+4n+D\) bytes. A set high bit of the first word marks a literal. Its low 31 bits are the inclusive start and the second word is the exclusive end. Literal ranges partition the payload in node order with no gaps or empty ranges. Otherwise, the words are two positive child IDs strictly smaller than the parent ID. Their concatenation in that order is the node's value. The number of nodes and payload bytes must each be smaller than \(2^{31}\). The reader enforces height at most 128 and expanded length at most \(2^{63}-1\) per node. The total across all records can exceed 64 bits. Every node must be reachable. Because every parent is newer than its children, checking that each node has an incoming root or child reference suffices.

### Grammar construction and cuts

A literal is interned by its exact bytes, and a join by the ordered pair of child IDs. Dictionary hash collisions are resolved by exact equality. Different parse trees can represent the same string. Equal IDs always denote equal strings within one archive. The encoder treats empty pieces as identities. The ordinary builder keeps successive groups of \(1,2,4,\ldots\) chunks and concatenates equal-size adjacent groups on carry. The final fold preserves order. Splitting a byte record into lines and retaining all line endings preserves the input. Explicit fixed widths, preexisting parts or repeated chunks can instead be supplied.

For an explicitly repeated chunk, a power of two is formed by joining the previous power with itself. Selected powers from the binary representation of the count yield the requested number of copies. This takes logarithmically many joins without constructing the expanded input. A zero count contributes the empty string. Symbolic examples made this way test compressed computation on a supplied repetition count.

The shifted-interval encoder samples up to nine anchors from one reference record. It tries the original offset, a right-aligned offset and a native search, in that order. A candidate needs a complete byte match. It extends both ends using exact slice comparisons and accepts disjoint target intervals of at least the configured minimum length. Alternatives can be missed. Every uncovered byte is stored literally. The union of endpoints splits the reference into a sequence of pieces. A balanced binary tree over these cuts represents any accepted interval by joins of its complete subtrees. Overlapping source intervals can share most of their nodes. Reordering the intervals in a target causes no issue because their spelling is position independent. The reference itself uses the whole tree.

The reader computes lengths in increasing ID order. At a join \(AB\), a cut requested entirely before \(|A|\) visits the left child, and one entirely after that boundary visits the right child with indices shifted by \(-|A|\). A cut crossing the boundary concatenates the requested suffix and prefix. This proves interval reads by induction, including cuts near the end of extremely long runs. The default single materialization limit is 64 MiB. The length and count operations do not materialize the records. For expansion the decoder can keep up to 2 MiB of shared node bytes plus Python object overhead. Returned output strings and intermediate copies consume additional space. The serialized grammar is read in memory with a 64-bit length and one small reference counter per node, plus a temporary height table during validation.

## Matching without expanding repeated records

The [matcher](matcher.md) starts in state 0 for each record. A byte sequence acts on the incoming state and returns a final state and an integer count of occurrences ending inside the sequence. This includes matches starting in an earlier chunk of the same record. For any split \(AB\), the first step gives \((q',c_A)\) from \(q,A\). The next gives \((q'',c_B)\) from \(q',B\). The result for the concatenation is \((q'',c_A+c_B)\). Each endpoint is counted once, even when occurrences overlap. Duplicate patterns have separate IDs. No record supplies state to the next record.

### Aggregate and per-record counts

In PFX1 each edge has one incoming state, determined by its unique prefix. A match ending on that edge occurs in exactly the number of records in its subtree. Multiplying its count by that multiplicity computes the aggregate. Propagating cumulative counts to terminals instead gives per-record counts. The total length passed to the step operation is exactly \(D\). There is one such operation per nonroot node and a state slot per node.

In SGR1 the same nonterminal may receive different states. The cache key contains both the symbol ID and the incoming state. A cache hit preserves the final state and every contribution by the concatenation identity above. The cache is local to a single query. Symbols referenced only once need no cache for correctness. The optional max_entries argument stops the query with MemoryError if the next insertion would cross its requested budget. The profile method reports the actual input bytes passed to step, node visits, cache entries and hits. A long literal can be processed repeatedly when its incoming states differ.

### Per-pattern frequencies

[histogram.py](histogram.py) counts visits to search states and propagates each mass to all terminal suffixes. At a nonterminal state, only its longest terminal suffix and the suffixes of that terminal can match. The first pass gives that terminal the mass. At a terminal state the current mass belongs to each pattern ID stored there. Passing it on to the longest proper terminal suffix in decreasing length order adds it to every shorter matching suffix exactly once. This also handles nested patterns with very large output multiplicity, without allocating occurrence triples.

For PFX1 use the same subtree weights as for aggregate counts. For SGR1 first discover all reachable pairs of node and incoming state and their final states. Parents are appended after both children. A reverse pass sends each pair's occurrence weight down both edges. When both edges name the same pair, add twice. At literal nodes the resulting masses count exactly how many times each incoming state occurs in the full expansion.

Let \(M\) be the longest pattern length. The automaton state is the longest suffix that is a trie prefix, of length at most \(M\). After at least \(M\) input bytes it depends only on those last \(M\) bytes. Thus the final state of a long literal is computable once from its suffix. For all starts of a shared literal, process the first \(M-1\) endpoints separately. Every endpoint thereafter has identical state regardless of entry, so scan the remaining bytes once with the sum of the incoming weights. The empty dictionary is handled directly. The profile reports the suffix preparation bytes separately from the weighted scan bytes. With \(s\) automaton states the explicit product has at most \(ms\) node-state pairs. Memory depends on reachable pairs. The optional entry cap aborts before storing a pair beyond the limit.
