# Independent checks and the cost of searching a radix tree

Run `python3 -B check.py` in the grammar directory or `python3 -B -m grammar.check` one level above it. Both invoke [differential.py](differential.py) and [slp.py](slp.py). To run just one suite from the grammar directory, use `python3 -B -m tests.differential` or `python3 -B -m tests.slp`. Python 3.10 or later suffices. Failures raise exceptions even under `-O`.

## Why long substrings need a separate path

Consider two records $a^D x$ and $a^D y$ and the absent needle $a^{D+1}$. Testing each suffix of the common edge against a freshly sliced needle prefix would copy and compare $D(D+1)/2$ bytes. A different bad case consists of all records $a^j$ for $1\le j\le D$. They share just $D$ edge bytes, yet restarting a descent from every terminal for a needle of width $\lfloor D/2\rfloor$ takes quadratic work in $D$.

The [PFX1 search](../prefix.py) uses optimized Knuth–Morris–Pratt transitions when a pattern longer than 64 bytes can cross an internal edge. At a node whose path has no complete match, retain the length of the longest suffix of the path that is a prefix of the needle. A child starts from that length. Induction on its edge bytes gives the same sequence of states as a literal scan from the root. On completing a match anywhere along an edge, every terminal below it qualifies, including duplicates. Returning that subtree's contiguous ordinal interval and skipping its descendants prevents a second report of the same input index.

The short-needle algorithm tests within-edge matches and proper suffixes of internal edges. The cutoff bounds each such suffix and remaining descent. Empty needles select all records. A needle longer than every record selects none. If every nonempty record occupies a single edge, the within-edge check suffices even for long needles.

### A bound that accounts for branching

Let $P$ have width $w>0$, with indices starting at zero. A border of a word is a proper prefix equal to a suffix, possibly empty. At a mismatch after $j$ matched bytes the next candidate length must be a border length of $P[0:j]$. If a positive candidate $k$ expects the same next byte as the failed comparison, that candidate fails immediately too. The optimized failure link `skip[j]` bypasses those candidates. In particular every positive retained $k$ satisfies $P[k]\ne P[j]$.

The construction maintains the longest border length $k$ of the prefix ending just before $j$. It stores $k$ if $P[k]\ne P[j]$ and otherwise stores `skip[k]`. To extend the border through byte $j$ it tries that byte at the current candidate, following optimized links on mismatch. Since the skipped candidates would fail the same byte, the first success gives the longest new border. The table starts with zero and takes linear time by the usual increase and decrease argument on this one sequential construction.

**Every two failure links at least halve the state.** Suppose $j\to k\to l$ with $k,l>0$. If $k\le j/2$, then $l<k$ suffices. Otherwise let $p=j-k$. The border $k$ makes $p$ a period of $P[0:j]$. If $l\ge p$, then

$$
P[l]=P[l-p]=P[k-p]=P[k].
$$

The first and last equalities use period $p$. The middle one uses the border of length $l$ of $P[0:k]$, at offset $l-p$ in that border. This contradicts the retained link $k\to l$. Thus $l<p<j/2$. A link to zero ends the fallback immediately.

Use the bit length of a state as its potential, with zero assigned potential zero. A successful byte increases potential by at most one. Each pair of failures on one byte consumes at least one unit and at most one failure per byte remains unpaired. On an edge of length $d$, work is therefore bounded by a constant times $d$ plus a constant times the incoming potential minus the outgoing potential. A parent can pass the same credit to several children. Summing on the visited tree, unary nodes cancel, and a node with $c>1$ children contributes at most $(c-1)\lceil\log_2(w+1)\rceil$ extra credit. The sum of these excess child counts is the number of leaves minus one. A skipped subtree can be treated as one leaf.

For $D$ stored edge bytes, $L$ leaves and $h$ qualifying input indices, a resulting upper bound including preprocessing, state initialization and sorting is

$$
O\bigl(w+D+L\log(w+1)+h\log(h+1)\bigr).
$$

This counts fixed-width byte and index operations. Each nonroot node has a nonempty incoming edge. With $m$ nodes, the long-search skip and state arrays together use $4(w+m)$ bytes of entries. The output list, temporary sorting space, archive and Python object overhead are additional.

The `crossing` checks exercise a 1,103-edge terminal chain, a 4,096-byte repeated edge, 128 periodic branches, and adjacent sibling labels that would give spurious hits if scanned as one record. Other cases force long partial matches and successes at widths 63, 64, 65, 66, 127 and 129. Every result is compared with direct byte membership on each original record, preserving duplicate order.

## Independent oracles and limits

The literal occurrence oracle searches one dictionary entry at a time, advancing by one byte after each match. Sorting by end, start and input pattern ID handles overlap and duplicate entries. Record cuts check every occurrence ending after the cut, including starts on the other side. Repetition, narrow candidate blocks, forced sparse transitions and dense fallbacks are checked separately. PFX1 edge counts come from adjacent sorted records by subtracting each longest common prefix. Explicit radix nodes are precisely the empty root, distinct whole records and adjacent longest common prefixes.

The binary format tests complement round trips. They construct valid archives from integer fields, try each truncation and single-bit change of small archives, then recompute checksums on selected malformed structures. These include invalid ordinal permutations, incorrect sibling order, malformed front-code lengths, missing children, unreachable grammar nodes and excessive heights. See [the archive specifications](../FORMATS.md) and [front coding layout](../frontcode.md). This is finite test coverage. A CRC provides detection of accidental damage without authenticating the source.

For SGR1, materializing a slice is governed by the requested length after normalizing the bounds. The default single-result allowance is 64 MiB. A decoder can additionally cache up to 2 MiB of expanded node bytes. Temporary concatenations, Python objects, the archive index and any results retained by the caller require separate space. In particular `list(archive)` can collect many independently permitted results. Full enumeration also expands all duplicates in a prefix tree.

Search stores summaries by node and incoming state. With $m$ grammar nodes and $s$ matcher states there are at most $ms$ such pairs. Aggregate search caches shared nodes, while per-pattern search explicitly constructs the reachable pairs. The optional `max_entries` limits cached entries, distinct from byte limits on decoded output. Counts can exceed 64 bits. A highly repetitive input can have a small grammar yet many incoming states at the same symbol.

For example, the `incoming_states` test uses 32 distinct one-byte prefixes and a shared literal of length $B$, plus duplicate records. For maximum pattern length 9 there are 96 reachable pairs, one per prefix, one per root and one for each state entering the shared literal. Only the first eight endpoints of the shared literal can depend on that state. The weighted histogram scan consumes exactly

$$
32+B+31\min(8,B)
$$

bytes. Preparing final states consumes another $32+9$ bytes when $B\ge9$ and $32+32B$ otherwise. Tests cover $B=8,9,10,4097$. At 4,097 bytes the two work figures are 4,377 and 41. These measure byte visits in the two phases. They exclude all other machine work.

## A symbolic check with no large expansion

Let $n=10^{12}+7$ and $U=(ab)^n$. The six records are $U,cUc,UcU,bUa$, the empty word, and $U$ again. A modular index into each repeated piece gives every byte of the tested 64-byte windows. For the ordered patterns

~~~text
ab  ba  aba  bab  ab  aa  cab  abc  abab  bca
~~~

the counts on $U$ are $n,n-1,n-1,n-1,n,0,0,0,n-1,0$. Wrapping with `c` adds one `cab` and one `abc`. The join through `c` adds those two and one `bca`. Wrapping with `b` and `a` adds two `ba`, one `aba` and one `bab`. Consequently the full per-ID vector is

$$
(6n,6n-4,6n-5,6n-5,6n,0,2,2,6n-6,1).
$$

The sum is $36n-15=36{,}000{,}000{,}000{,}237$. The 561-byte encoding represents $12n+5=12{,}000{,}000{,}000{,}089$ bytes. Aggregate search passed 20 literal bytes to the matcher, checked by a separate counting wrapper. Per-pattern search recorded 20 weighted-scan bytes and 20 suffix-preparation bytes. The tests also check exact cache limits and one fewer entry. A separate example uses three runs of $2^{63}-1$ identical bytes and verifies sums beyond the 64-bit range. These examples start from explicit run counts and establish no compression ratio for general input.
