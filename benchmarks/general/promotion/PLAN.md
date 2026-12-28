# Confirmation plan for second-visit prefix indexing

## Question

Given an immutable ordered table, return the first zero-based position matching each supplied key or −1. Does waiting for a position's second scan help relative to indexing it on the first scan? Does either beat direct search, a table of answers or an eager index? This is an independent synthetic test designed with knowledge of the CE algorithm. It is separate from selection among proposals. No outcomes or other application streams were used to choose these conditions.

Rows support random access. The key projection is pure and fixed. Equality is reflexive and consistent with hashing. Each lookup returns one plain integer before the next lookup can be used. The implementation processes requests in order with no knowledge of future keys. Only the supplied sequence of answers is observable.

## Frozen cases

Seeds `9270049` and `67034911` each give eight independent snapshots per domain and request pattern. M is the number of rows in one snapshot.

| Domain | M | Order and lookup |
|---|---:|---|
| route | 384 | Stops in travel order, exact stop code strings. First visit to a stop. |
| stock | 1,024 | Stocked shelves in picking order. First shelf with a given integer SKU, exposed through itemgetter(1). |
| branch | 384 | Directory listings in display order. First matching branch title after trimming, case folding and NFC normalization. |

One eighth of the rows duplicate an earlier key. Duplicates enter after the first quarter. Requests arrive as final keys. Formatting a query from user text would be common upstream work. Each snapshot gets one of four patterns.

| Pattern | Ordered request stream |
|---|---|
| reuse | Shuffle 32 requests cycling over five present keys and one absent key. |
| cold | Sample 32 distinct present keys throughout the directory. |
| spike | Shuffle 31 distinct keys from the first eighth with a single miss. This deliberately favors waiting to index the tail. |
| pair | Two distinct misses. Both pay a full scan under CE and the second incurs updates. This attains its worst equal-price ratio against direct. |

A full cap allows M persistent dictionary entries and a quarter cap allows M/4. Each cap receives exactly the same rows and requests. Caps count keys, excluding transient objects, hash-table slack, output, inputs and scalar metadata. Entry counts cannot predict bytes. An index may use positions [0,K) only and keeps the earliest position for each key. The answer cache can keep results from anywhere. Every stream fits its answer budget, including misses. No cross-snapshot state.

## Methods

* **direct** uses native tuple.index for exact stop codes and a short-circuit enumerate loop with a bound projection elsewhere.
* **answers** saves direct hits and misses in a dictionary. Admission stops at K.
* **eager** uses a reverse-order dictionary comprehension over [0,K). It scans the uncached tail on a miss if K is smaller than M.
* **once** promotes each eligible position the first time it is scanned.
* **delay** scans the first request directly, then promotes on the first subsequent visit.
* **ce** uses the frozen CE TwoTouch class unchanged. It promotes each eligible position during its second scan.

Once and delay use the exact same CE scan and update loops. Setting `seen=K` before their first promotion marks the whole prefix eligible for insertion. A hit during promotion keeps `seen=K`. Reaching K leaves the same value after the tail scan. Thus once and CE use one implementation with different admission. The frozen class always calls its projection, even on identity, while the direct, answers and eager controls exploit known identity. These stronger controls measure a practical alternative. The two progressive rules isolate the policy change.

## Paired design

The 48 conditions cross three domains, four request patterns, two seeds and two caps. Condition order is fixed by Random(915367). One complete warm pass per method precedes two independently relabeled six-row Williams squares. Each method occurs twice at every position, and each distinct ordered pair occurs twice in adjacent positions within measured rows. Warm values are separate. Primary comparison uses the ratio of median total nanoseconds for once to median total nanoseconds for CE in each condition. Also report each other control, sums of condition medians, geometric means of paired ratios, strict wins, ties and losses against controls and the fastest per-condition control. Ratios above one favor CE. No selecting or retuning by interpreter or condition. Repeated caps are paired views of the same input.

Each clock interval starts with fresh, unprojected immutable rows and ready requests for all eight snapshots. It covers dispatch, constructing all method state, all lookups, ordered tuple creation and release of scratch and indexes. Answers stay live through the stop and are compared to the oracle immediately afterwards, including exact types. Generation, cloning, imports, diagnostics, oracle construction and checking are outside. Cloning recreates nontrivial strings and large integer keys to avoid carrying warm string hashes or object identity hits across methods. This describes repeated calls with fresh state in a live interpreter. It excludes interpreter startup, input transport and disposal of returned answers.

## An independent price check

For q ≥ 2, direct scan depth d includes the matching position and equals M on a miss. Let A and B be the largest and second largest depths clipped at K, including ties. Let T sum the excesses above K. The positive caps used here give the following exact logical counts per snapshot.

| Rule | Scan visits | Update attempts | Probes |
|---|---:|---:|---:|
| once | A + T | A | q − 1 |
| ce | A + B + T | B | q − 2 |

Each eligible position is visited once if reached by once. CE revisits it once if two requests reach it. All tail visits remain. A probe begins once the promoted prefix is positive. These counts are checked against CE's diagnostic instrument outside the clock. Counts for the other policies follow from the ordered oracle depths and their admission rules. Each record includes maximum simultaneous dictionary entries for one snapshot.

If a visit costs s, an update u and a probe p, CE saves work precisely when u(A − B) + p > sB in this model. Equal prices give 2B < A + 1. Tables sum increments within each group and show the break-even insertion price assuming p = s. This model omits control costs, hash collisions, allocation and different native loops. It supplies a sensitivity check, independent of the measured elapsed comparisons. CE's 1.5 bound concerns direct and fixed-prefix alternatives at equal prices. Once and answer caching lie outside that comparator.
