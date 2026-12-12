# Count shared bytes once, then test the shortcut

A measurement log can repeat the same header hundreds of times. A [radix tree](prefix.py) stores the common beginning once. In the [recorded run](measurements.json), it counted **139,776 overlapping matches in 0.789 ms of CPU time** across 256 records with four recurring headers. The fastest of six uncompressed controls cached whole lines and took 2.643 ms. That gives a **3.35× speedup** on an open archive. A simpler way to group these same records beat the tree in a separate comparison.

## Why a compressed search is exact

As the matcher follows a branch, it remembers the longest suffix that could start a dictionary word. Each child inherits that state. A word can start in a shared header and end in a variable field. A match ending inside an edge belongs to every record below it, so the search adds the number of those records. The tree passed just 19,854 bytes of the 1,248,768 input bytes to the matcher.

The 48 dictionary entries include 47 distinct words. The repeated entry for `humidity` contributes another 4,096 matches. Independent byte searches verified the total. All archive formats preserved the records, including order, duplicates and line endings.

Packing took 0.846 ms, opening and checking took 0.457 ms and compiling the dictionary took 0.246 ms. Adding those medians to the query gives an estimated first search of 2.338 ms. Preparing the line cache took 1.247 ms, giving 4.136 ms with compilation and search. The tree occupied 26,914 bytes versus 27,060 for zlib level 6 and 5,256 for xz preset 0. Full decoding favored zlib at 0.375 ms versus 0.867 ms for the tree.

Query-time allocations tracked by CPython peaked at 7,910 bytes with the tree versus 27,688 for the line cache. This excludes the prepared data and matcher. With one common header, factoring it out took 0.351 ms versus 0.638 ms for the tree.

## When the repeated part moves

The [binary grammar](phrases.py) shares exact spans even after different prefixes. A pattern of length at most M can depend on preceding text only at the first M−1 endpoints of a shared literal. A [literal cache](matcher_sync.py) uses that limit to avoid rescanning its interior.

For identical text in the middle of each row, a cached grammar search took 0.660 ms versus 1.851 for the fastest control. For three binary fields reordered with changing gaps, it took 1.530 ms versus 5.120. Packing and opening took 6.817 ms versus 0.772 to split lines. The second query recovered that extra setup cost. Random records favored the control at 0.804 ms versus 0.950 for the tree.

## A stronger comparison

The [independent challenge](CHALLENGE.md) groups rows by their first eight bytes, then finds the actual common prefix of each group. On the same four headers this took 0.769 ms for the first search versus 1.459 for the tree, including setup and compilation. Warm queries took 0.401 and 0.508 ms. This alternative computes totals without building an archive or offering indexed reads.

A second test shuffled 40 items in each of 96 manifests. Counting identical fields with their surrounding delimiters and subtracting the duplicated delimiters gave 47,167 matches. It took 0.262 ms per warm search versus 0.485 with memoized lines. The line cache won the first search at 0.897 versus 0.917 ms. With one-use items the field method took 7.600 ms for a first search versus 4.365 for a direct scan. Sampling picked direct execution there but raised the total to 4.743 ms. Even deciding which shortcut to use costs time.

## Reproduce both runs

Use Python 3.10+ with lzma in this directory.

~~~sh
python3 -B check.py
python3 -B bench.py --rows 256 --repeat 3 --memory --xz --histograms --json
python3 -B challenge.py
~~~

All inputs are synthetic. The original run used three CPU trials on Python 3.15.3. The challenge used five shuffled rounds and measured first searches directly. Compare medians within a run. Hardware, load and repetition patterns affect the result.