# Count each shared prefix once

A collection of measurement records often starts with a few long headers. Searching each record independently reads those same headers hundreds of times. In a test with four recurring headers, a compressed radix tree counted **139,776 overlapping occurrences in 0.789 ms of CPU time**. The fastest tested alternative that kept the records uncompressed cached whole lines and took 2.643 ms. That gives a **3.35× speedup** for a query on an open index. Scanning the original records independently with the same automaton took 36.156 ms, about 46 times as long.

These are measured runs of working Python code on deterministic synthetic data. The 256 records contained 1,248,768 bytes. All counts agreed with independent byte searches. Every archive was decompressed and compared to the complete input, including order and multiplicity.

## Where the time went

The [radix index](prefix.py) stores a common beginning once and branches wherever two records differ. A dictionary search carries its current automaton state into each child. If a pattern ends partway along an edge, that occurrence belongs to every record below the edge. Multiplying by the number of those records preserves duplicates. Inheriting the parent state also catches a word that begins in the header and ends in a variable field. The four-header index passed only 19,854 bytes to the matcher.

Building the tree took 0.846 ms, opening and checking it took 0.457 ms, and compiling the 48-pattern dictionary took 0.246 ms. Adding these to the measured query gives 2.338 ms for a first search. The line cache needed 1.247 ms to prepare the lines and the same dictionary setup, giving 4.136 ms by the same calculation. These totals add separate medians.

The serialized tree occupied 26,914 bytes. For comparison, zlib level 6 took 27,060 bytes and xz preset 0 took 5,256. Full decoding was slower than zlib, 0.867 versus 0.375 ms. During the query Python traced 7,910 additional peak bytes for the tree versus 27,688 for the line cache. Those figures exclude the prepared inputs, index and matcher. They do not measure total process memory.

## When the repeated part moves

The [binary grammar](phrases.py) also handles identical spans appearing after different prefixes, even in a different order. It checks candidate anchors byte for byte and stores any missed span literally. A long shared literal can follow many different automaton states. If the longest dictionary word has length M, only the first M−1 match endpoints in the literal can depend on the preceding text. The optional [literal cache](matcher_sync.py) exploits this fact.

| Generated records | Best uncompressed control | Indexed query | CPU gain |
|---|---:|---:|---:|
| Four headers | 2.643 ms | 0.789 ms, radix | 3.35× |
| Same text in the middle | 1.851 ms | 0.660 ms, grammar with cache | 2.80× |
| Three binary fields reordered with variable gaps | 5.120 ms | 1.530 ms, grammar with cache | 3.35× |

The last case cost 6.817 ms to pack and open versus 0.772 ms to split the lines. With these timings, the second query recovers the extra setup cost. A single universal header favored the simpler common-prefix control, 0.351 versus 0.638 ms for the radix index. On random data the index grew 32,768 bytes to 38,894 and took 0.950 ms to search versus 0.804 ms for the best control.

## Reproduce

Run in this directory with Python 3.10+ and its lzma module.

~~~sh
python3 -B check.py
python3 -B bench.py --rows 256 --repeat 3 --memory --xz --histograms --json
~~~

The [recorded run](measurements.json) used Python 3.15.3 on arm64 Darwin. Times are median process CPU over three trials with allocation tracing measured separately. Controls include native byte searches, an automaton, both with whole-record deduplication, one maximal common prefix, and memoized lines. The grammar timings above use the synced row, which creates a fresh cache per query. Input generation and file I/O are excluded. Hardware and data distribution affect timing. The [README](README.md) gives working examples and limits.
