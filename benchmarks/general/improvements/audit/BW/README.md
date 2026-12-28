# Reusing a failed capability search across different orders

A machine may support every pair of three tools without supporting all three at once. Adding different accessory requirements to that impossible order produces a stream of distinct failures. A cached successful machine cannot explain any of them.

## A repeated full search

The capability search tries the source's previous witness, defaulting to the first machine. After failure it selects the highest required bit missing from that machine. Every eligible alternative must have that bit. A posting list for it is useful when the bit is selective.

Consider a shop with 128 distinct machines and three constrained tools A, B and C in descending bit order. The first machine offers B and C. The other 127 alternate between A with B and A with C. Every machine also offers the same eight basic accessories. Other optional tooling distinguishes the machines.

The audit requests all three tools with each of 192 distinct accessory masks, interleaved across eleven sources. Every pair of required features is available together somewhere. Even the largest demand has fewer bits than the most capable machine. Dropping any one of A, B or C makes each order feasible.

Every unmodified demand fails, so no successful witness enters the cache. The first machine lacks A, and all 127 others enter the A list. No entry can end the search early. Reusing the list still requires 192 times 127 candidate visits. Adding the initial probes gives 24,576 machine checks, exactly as many as direct enumeration, plus the work of building the list and computing the capability limit. With m machines and e events of this form the list alone costs e(m − 1) visits.

## A one-mask remedy

The audit tests a variant that remembers one impossible subset across all sources. A new demand containing the remembered subset is immediately impossible. The rule table must remain fixed for this inference.

1. After a failed witness probe, start a conflict mask with the chosen missing bit. It excludes every machine outside the posting list.
2. Walk the list. Skip a machine that already lacks part of the conflict. Otherwise test the complete demand. If it fits, save the successful witness and return true.
3. After a failed complete test, add one required bit missing from that machine. The prototype chooses the highest such bit.
4. Only an exhausted list proves the conflict. Save it and return false.

The conflict stays inside the demand. Every visited machine lacks a conflict bit, and adding bits preserves that fact. At exhaustion no machine covers the conflict, so none can cover a superset. Each failed complete test inside the list adds a new bit. For a rejected demand with k required bits, at most k minus one such tests can follow the initial pivot. A first rejection can still visit every entry. The subset is sufficient and need not be minimal.

## Work and counterexample

For a second family, the first machine offers B and D while all others offer A and C. Orders alternate between requiring A with B and C with D. Both pairs are impossible. A one-entry cache overwrites the proof needed next.

| Work on 192 orders | Shared triple | Alternating pairs |
| --- | ---: | ---: |
| Submitted list visits | 24,384 | 24,384 |
| Prototype list visits, each checking the conflict | 127 | 24,384 |
| Prototype complete demand tests within those visits | 2 | 192 |
| Prototype conflict probes before a search | 191 | 191 |
| Orders rejected by a cached conflict | 191 | 0 |
| Submitted initial witness probes and demand bit counts, each | 192 | 192 |
| Prototype initial witness probes and demand bit counts, each | 1 | 192 |
| Machine tests to build lists, each method | 128 | 256 |
| Machine bit counts to compute the maximum, each method | 128 | 128 |

The submitted counts follow from the verified pivot and list sizes on all-false streams. The prototype reports its own counters. Each method also performs mask arithmetic, dictionary operations, allocation and output construction. These counts establish no elapsed-time result. The original program's separate bitset control can also avoid individual list visits by intersecting machine sets. It pays up front for all capability postings and was outside this comparison.

Alternation pays for conflict checks with no reuse. Two entries would retain both pairs, at the price of extra probes. Positive-heavy workloads can also lose because new witnesses must pass the conflict check inside the list.

A similar certificate applies to a package selector that must find a single edition supplying every requested feature. A system that can combine features across several editions needs a different proof. Any change to the available editions can invalidate cached failures.

## Independent checks

The audit compares a simple existential reference, direct evaluation and the submitted implementation on complete immutable Boolean tuples. It rechecks retained replies after subsequent jobs. Every station case also exercises the certificate variant.

* Station tests enumerate every subset of the eight three-bit machines in both rule orders. They also cover bit 255, repeated rules, zero demands, removal of each member of the conflicting triple, and addition of a fully capable machine in a new job.
* Mark tests flip the high bit in every subset of the eight byte positions. All references have those bits clear, so the anchor is closest. The tests cross the four-pixel boundary and the transition to packed residual lists, reverse and duplicate rules, and alternate dense survivors with misses.
* Manifest tests enumerate short sequences of overlapping fields, including empty fields and binary bytes. Longer records move watched fields across the 1,024-byte position-hint threshold. Each application includes empty rule and event cases.

All three primary methods agreed on 15,034 ordered Booleans across 546 jobs. The certificate variant agreed on all 524 station jobs. All 1,616 saved tuples passed the subsequent check. The constructed families isolate particular mechanisms. They do not estimate the prevalence of incompatible tool combinations or the best cache size for production traffic.
