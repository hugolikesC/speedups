# Two shortcuts for overlapping dictionary counts

Run `python3 -B challenge.py` here with Python 3.10 or newer. The script uses only the local modules and standard library. It compares **aggregate counts** across independent byte records. Both shortcuts retain enough information to count duplicate patterns and overlapping matches. Neither provides a serialized archive or indexed reads.

## What changed the result

On the four recurring headers, grouping rows by their first eight bytes reduced the first search from 1,459 µs for the radix archive to **769 µs**. Within each group, the lexicographically first and last records determine the true common prefix. Search it once, multiply its count by the group size and continue from the saved state on each tail. Any grouping is correct. Eight bytes happens to separate these four headers.

The [original measurements](measurements.json) compare six uncompressed controls. Their reported 3.35× gain on an open tree is correct for that comparison. The stronger grouping control changes which method wins on this dataset.

The second shortcut targets repeated fields in changing order. In `Fields`, split each row on a nonempty marker with ordinary nonoverlapping `bytes.split`. For three fields `A`, `B` and `C` separated by `D`, count

~~~text
hits(AD) + hits(DBD) + hits(DC) − 2 × hits(D).
~~~

Every match contained in a separator appears in two neighboring windows and is subtracted once. All other matches occur in one window unless they reach strictly past both ends of an entire separator. In that case the marker must occur in `word[1:-1]`. The method checks this condition for every query and falls back to scanning the original rows if any word could span a separator. This conservative check also covers self-overlapping markers and empty fields. The representation combines identical windows by signed multiplicity and retains row references for fallback.

## Timed comparison

One CPython 3.15.3 run used five shuffled rounds after one warmup. All numbers are median process CPU microseconds per batch. Setup constructs the representation. First measures that setup, dictionary compilation and the first count together. Warm measures the next count with prepared data and dictionary. Each line-cache query and each synced grammar query starts with a fresh cache. Fresh here refers to the algorithm's cache. Python can reuse hashes of existing byte strings. Dataset generation, the independent oracle and printing are outside the timer.

| Input | Method | Setup | First | Warm |
|---|---|---:|---:|---:|
| Four headers | Memoized lines | 929 | 3,425 | 1,745 |
| Four headers | Radix archive | 774 | 1,459 | 508 |
| Four headers | Eight-byte groups | 167 | 769 | 401 |
| Reordered items | Direct automaton | 1 | 4,453 | 3,976 |
| Reordered items | Line grammar | 3,697 | 5,201 | 1,284 |
| Reordered items | Memoized lines | 167 | 897 | 485 |
| Reordered items | Weighted fields | 548 | 917 | 262 |
| One-use items | Direct automaton | 1 | 4,365 | 4,252 |
| One-use items | Weighted fields | 1,358 | 7,600 | 5,998 |

The original 256 records produced 139,776 matches. The new synthetic manifests contain 96 orders with 40 items each. The reusable panel shuffles items drawn from a pool of 64. It gave 47,167 matches with 48 pattern IDs. Weighted fields processed 213 distinct terms totaling 11,850 bytes for 225,014 input bytes. They won the warm comparison by **1.85×** over memoized lines. The first search was slightly slower. With a different item code on every line, 3,937 terms grew to 282,639 bytes for 225,024 input bytes. Direct scanning beat weighted fields on both the first and warm searches. Term bytes exclude rows, containers, weights and temporary allocations.

## Can a sampler pick the winner?

`choose` defaults to a direct scan on small inputs or tiny dictionaries. Otherwise it samples at most 12 rows by byte position, inspecting at most 8 KiB from each. It tries groups if estimated prefix savings reach half the sample, skips very short fields and estimates the cost of weighted terms with a 20-byte allowance per term. For a word spanning a separator, it can choose memoized lines. These cutoffs are heuristics. Long rows, changing distributions and the expected number of future queries can alter the best choice.

| Input | Chosen method | Direct first µs | Chosen first µs |
|---|---|---:|---:|
| Four headers | Groups | 24,988 | 813 |
| Reordered items | Fields | 4,453 | 1,074 |
| One-use items | Direct | 4,365 | 4,743 |
| Last quarter new | Fields | 4,255 | 2,842 |
| One pattern | Direct | 190 | 194 |
| Word across the marker | Memoized lines | 4,267 | 1,007 |
| Three orders | Direct | 221 | 221 |

Direct here uses the flat matcher. The chosen first time includes selection. On the mixed panel memoized lines won the first query at 2,107 µs. For one word the native byte control took 167 µs. Weighted fields took 647 µs initially but only 79 µs warm. On one-use items even selecting direct execution added about 9%. There is no universal timing win here.

The script checks each first and warm answer against independent advancing byte searches and runs 2,032 small comparisons covering repeated, adjacent and overlapping markers. Timings depend on the machine, interpreter and load. Rerun on representative data before choosing a method.
