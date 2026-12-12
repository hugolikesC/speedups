# Exact overlapping dictionary search

[matcher.py](matcher.py) preprocesses a collection of nonempty byte strings once and searches arbitrary binary data. It uses Python 3.10+ and the standard library. All offsets are in bytes. Encode text explicitly when byte positions are appropriate.

~~~python
from matcher import Matcher

m = Matcher([b'aba', b'ba', b'aba', b'a'])
assert m.count(b'ababa') == 9
assert list(m.finditer(b'aba')) == [
    (0, 1, 3), (0, 3, 0), (0, 3, 2), (1, 3, 1), (2, 3, 3)
]
q, first = m.step(0, b'ab')
r, second = m.step(q, b'aba')
assert (r, first+second) == m.step(0, b'ababa')
assert list(m.find_from(q, b'a', offset=2)) == [
    (0, 3, 0), (0, 3, 2), (1, 3, 1), (2, 3, 3)
]
n = 10**30
assert m.repeat(0, b'ab', n)[1] == 4*n-3
~~~

* `Matcher(patterns)` snapshots the pattern sequence. Each pattern's zero-based input index is its ID. Identical patterns have separate IDs. An empty list matches nothing. An empty word raises `ValueError`, and non-byte words or data raise `TypeError`.
* `finditer(data)` yields overlapping `(start, end, ID)` triples. The matching slice is `data[start:end]`. Order is increasing end, then increasing start, then increasing ID.
* `count(data)` counts exactly those triples. It can avoid enumerating matches even on very repetitive input.
* `step(q, data)` returns a new state and the number of matches whose last byte falls anywhere in this chunk. Start each independent stream in state 0. A nonzero state carries possible earlier starts. An empty chunk returns the old state and zero. States belong to one matcher. Integer indices outside `range(m.state_count)` raise `ValueError`. Booleans and non-integers raise `TypeError`.
* `find_from(q, data, offset=0)` yields just those matches, with the first byte of the chunk at position `offset`. A match can start before that position. With no offset it can have a negative start.
* `repeat(q, data, copies)` equals applying `step` to that many consecutive copies. The nonnegative integer exponent and match totals can be arbitrarily large. No repeated string is constructed.

For a collection with shared prefixes, save both the state and the cumulative count at a branch, then resume each outgoing edge from that same state. [prefix.py](prefix.py) does this for an indexed archive. The matcher retains its dictionary and transition tables. It keeps no cache of input chunks.

## Why the transitions compose

A trie state denotes the longest suffix of bytes already consumed that is also a dictionary prefix. Include the empty prefix. Append one byte, taking its edge if possible. Otherwise follow the longest proper suffix in the trie and try again. Every shorter viable candidate occurs on this chain. This is the Aho–Corasick transition. A breadth-first construction makes all needed shorter transitions available. For at most 8,192 branching or unary states the implementation builds 256-way transition rows and lets leaves share their failure row. Larger tries use sparse edges and explicit failure links.

Each state holds its terminal IDs in input order, a link to the longest strictly shorter terminal suffix and the total ID count along that chain. The terminal chain visits matches ending here in decreasing length order, so their starts increase. Summing the stored weights over the input counts all IDs, including suffixes, duplicate words and overlaps, without materializing hits. In a sparse scan every successful edge increases depth by one, and each failure decreases it. Starting at the root, the ordinary scan therefore takes linear transition work in the input length. Enumeration additionally costs one yield per occurrence. For a resumed sparse scan the initial depth contributes to the bound.

Write $T_B(q)=(q',h)$ for one chunk. For $T_C(q')=(q'',k)$, processing $BC$ from $q$ gives $(q'',h+k)$. Every occurrence is charged to the unique chunk containing its last byte. No match at a boundary is lost or counted twice. If the longest pattern has length $L$, the state is determined by the final $L$ bytes whenever that many have arrived. Only the first $L-1$ bytes of a fresh chunk can end a match that began earlier. A native counting pass on a long chunk first accounts for those endpoints with the old state, then searches for later endpoints using a start bound specific to each pattern length. The final state is reconstructed by scanning at most the final $L$ bytes from the root.

For a fixed repeated nonempty chunk of length $b$, after at most $\lceil L/b\rceil$ copies the final $L$ bytes are fixed at every further copy boundary. Once a step returns its entry state, determinism makes its count identical on all remaining copies. Thus `repeat` needs at most $\lceil L/b\rceil+1$ calls to `step`, independent of the exponent. An empty chunk is already a fixed point. In the example, $n$ copies of `ab` contain $n$ matches of `a`, $n-1$ of `ba` and $2(n-1)$ IDs for `aba`.

## Choosing faster byte operations

The ordinary automaton remains available on every input. The following exact shortcuts address different costs of interpreted loops.

1. **Few words.** For at most 24 distinct words, a per-word native scan can beat a per-byte Python loop. Two occurrences of the same word can overlap exactly when a proper nonempty prefix is also a suffix. Intersecting the trie path with the terminal's proper failure chain checks this condition. Only unbordered words use `bytes.count`. The rest use `bytes.find` advanced by one byte, with fallback on dense hits. Enumeration can heap-merge the ordered occurrence streams. If the heap becomes busy, the current end position is finished before resuming the automaton from its exact suffix state.
2. **Common prefix at fixed width.** Search for the common prefix, advancing one byte after each candidate. Check the entire fixed-width slice against a dictionary of literal words and associated IDs. A prefix hit alone never accepts a word.
3. **Many fixed-width words.** For at least 16 distinct words of width 2 through 256 without a common leading byte, assign each distinct word to one of eight groups. For selected offsets $j$, build a 256-entry byte table $A_j$. Bit $g$ in $A_j[c]$ means some word in group $g$ has byte $c$ at offset $j$. For each possible start $i$, compute

$$
 B_i=\mathop{\mathrm{AND}}_j A_j[\mathrm{data}[i+j]].
$$

A true word leaves its own group bit set at every offset. A nonzero result can combine bytes from different words. Every survivor is checked by full byte equality. `bytes.translate` evaluates one column at a time over up to 65,536 candidate starts. Packing columns via `int.from_bytes` lets bitwise AND work on a block in native code without carries between positions. The final block uses explicit byte length, preserving leading and trailing zero masks.

Up to eight distinct offsets are selected. Under a uniform independent byte model, for a given group multiply the fractions of byte values present at each tested offset. The sum over groups is an upper bound on the fraction of surviving starts in that model. It guides how many offsets to test and whether to enable the filter. The actual data can have any distribution. A block with too many candidates switches to ordinary matching. Counting discards the partial count and rescans. Enumeration has already completed all starts before the dense block, including starts that cross its boundary. Because all lengths are equal, it can resume at the block's first start in state zero.

The dense row cap uses roughly 16 MiB of pointer slots on a 64-bit build, plus trie metadata, word storage and Python object overhead. Only transition rows are capped. Total memory also depends on the dictionary. Construction time and memory matter for a single brief search. Large unstructured dictionaries can favor sparse transitions. The word frequencies, distribution of bytes, interpreter, number of repeated queries and output volume all affect the fastest choice.

## Measured comparison and reproduction

The table gives median process microseconds from five trials on arm64 CPython 3.15.3. Build includes discarding a fresh object. Each later column reuses its preprocessed data. The first three rows use 32,768 bytes with 64 planted six-byte patterns from a list of 512. The first two searches use only the first 4 and 24 patterns. The fields row uses 512 eight-byte keys and 32,768 bytes of generated records. The final row has 65 patterns, including duplicates and many overlapping suffixes, on 9,216 bytes. The byte windows, per-word counts and specialized field lookup apply only on the indicated panels.

| Panel | Hits | Build | Repeated find | Per-word count | Every window | Field lookup | Ordinary automaton | count | step | Enumerate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Few | 1 | 31 | 108 | 84 | 5207 | — | 655 | 110 | 109 | 84 |
| Middle | 4 | 139 | 501 | 557 | 4450 | — | 672 | 188 | 187 | 187 |
| Many | 64 | 3489 | 11219 | 10645 | 4482 | — | 1081 | 426 | 403 | 428 |
| Fields | 552 | 490 | 11900 | 10116 | 5370 | 186 | 928 | 309 | 274 | 336 |
| Overlap | 92660 | 128 | 5746 | — | — | — | 539 | 358 | 285 | 10263 |

In the many-pattern case a reused count took about 39% of the ordinary automaton time and 9.5% of the time for checking every window. A direct per-word count won on four unbordered words. The hand-specialized field lookup also beat the general matcher. On the overlapping panel, counting was substantially cheaper than producing 92,660 triples. Ordinary scan, count and step can execute the same inner loop on this panel. Small timing differences between these calls are noisy. Time includes no disk or external service.

Run [the benchmark](matcher_bench.py) from this directory with assertions enabled. A dash in the table means the benchmark omitted that inapplicable operation. The script checks every answer against overlapping native searches before timing it. The `_scan` call is a diagnostic for the ordinary automaton.

~~~sh
python3 -B matcher_bench.py
~~~

The [differential tests](tests/differential.py) cover complete ordered occurrences, split boundaries, duplicate patterns, invalid inputs and archive-level counts.


## Reusing one literal after different prefixes

[matcher_sync.py](matcher_sync.py) provides an optional shortcut for large literals shared by multiple records. Many entry states can reach the same grammar node. Caching only the outgoing state would lose crossing matches. Caching a separate full scan per incoming state can repeat most of the work.

For a literal $X$ of at least $L$ bytes, write $P$ for its first $L-1$ bytes, or the empty string for an empty dictionary. Let $H(q,X)$ denote the count returned by `step`. Pick any entry state $s$ and compute

$$
 A = H(s,X) - H(s,P).
$$

Every match contributing to $A$ ends on or after byte $L$ counted from one. Its entire word lies inside $X$. Consequently $A$ is independent of $s$. The final state $r$ is also independent of $s$ by the suffix property. From any incoming state $q$ the exact result is $(r, A+H(q,P))$. This handles every dictionary state, including terminal states and nonterminal prefixes that ordinary record starts never expose.

~~~python
from matcher import Matcher
from matcher_sync import Literal, SharedLiterals

m = Matcher([b'xy', b'xy', b'y'])
q, _ = m.step(0, b'x')
x = b'y' + b' ' * 4096
plan = Literal(m, x, entry=q)
assert plan.step(q) == m.step(q, x) == (0, 3)
assert plan.step(0) == m.step(0, x) == (0, 1)

cached = SharedLiterals(m)
assert cached.step(q, x) == (0, 3)
assert cached.step(0, x) == (0, 1)
assert (cached.misses, cached.hits) == (1, 1)
cached.clear()
~~~

Use `Literal` when the caller already knows the repeated block's identity. The first computation retains the boundary prefix and scalar results. Reuse from a new state scans at most $L-1$ bytes. Shorter literals raise `ValueError`. For an existing [phrase grammar](phrases.py) or [prefix archive](prefix.py), pass a fresh `SharedLiterals(m)` to `archive.count` or `archive.counts`. This adapter requires no changes to the archive. It compares entire byte keys, and hashing and checking equal slices can still cost time proportional to the literal length. By default it caches literals of at least 256 bytes and at least $L$ bytes, with a least-recently-used limit of 128 entries and 1 MiB for keys plus retained prefixes. The keyword arguments `minimum`, `max_entries` and `max_bytes` adjust those limits. Object metadata uses additional memory. Ineligible chunks go directly to the matcher. Use a separate adapter per concurrent reader. The original matcher never retains input blocks.

### Verifying the two archive scans

A prefix archive gives each edge the search state after its parent. Each edge's count contributes once to every record in that subtree. In preorder, the number of records is the cumulative terminal rank through the subtree's last node minus the cumulative rank just before the node. This includes repeated records and records terminating at internal nodes. Empty records contain no hits. In the phrase grammar the two children are evaluated consecutively with the left child's exit state passed to the right child. A shared-node cache keyed by node and incoming state preserves both components. Every record starts again in state zero.

[matcher_audit.py](matcher_audit.py) constructs every trie prefix as a witness, checks the full state set, and compares each state's chunk result against overlapping byte searches and a longest-suffix lookup. It also counts each ID separately via terminal links and verifies both archive totals and individual records with direct and adapted matchers. The run covered 752 incoming states across dense and sparse configurations and 3,036 records. It includes a grammar representing two records of $10^{14}$ copies of `ab` with materialization disabled.

~~~sh
python3 -B matcher_audit.py
~~~

The same command times 48 distinct states entering an 8,192-byte generated literal. The archive benchmark includes both short terminal records and the long records extending them. Each timed call builds a fresh plan or adapter and reuses an existing matcher and archive. All aggregate archive results were 240. The following median process microseconds use five trials on arm64 CPython 3.15.3.

| Workload | Direct | Reuse | Cache hits |
|---|---:|---:|---:|
| One explicit plan, 48 visits | 14,497 | 263 | — |
| Phrase grammar, same literal | 13,110 | 760 | 47 |
| Prefix archive, same literal | 15,902 | 819 | 47 |
| Phrase grammar, distinct literals | 12,920 | 13,150 | 0 |
| Prefix archive, distinct literals | 15,735 | 19,222 | 0 |

This optional cache helped when several states entered the same long label. It slowed both controls with distinct labels. The command prints both controls so the cost of missed reuse remains visible.
