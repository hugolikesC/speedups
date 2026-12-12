# Should the next query pay for an index?

Imagine eight independent files of measurements. Every file receives one request for the total of its values. Seven files will never be queried again. One will receive another 255 questions about different ranges of rows. At the beginning the requests all look the same. Preparing a prefix table for every file wastes work on seven of them. Scanning from scratch forever is expensive on the remaining one.

The [online selector](../speedups/queries.py) answers each request as it arrives, keeping a separate decision for each fixed dataset. In this [eight-file experiment](../benchmarks/queries/mixed.json) it took 0.639 milliseconds in total, including setup. Always preparing took 1.670 milliseconds. Always scanning took 8.055 milliseconds. A version told in advance which file was popular took 0.379 milliseconds. These are measurements on synthetic arrays in memory. They include no disk or network delays. Both timing experiments used generated data, seven timed rounds after a warmup and independent comparisons of every answer.

## The reusable decision

The caller supplies two ways to produce an equivalent result. One works immediately. The other requires building reusable state. The caller also supplies a setup cost and a pair of estimated costs for each request. All three costs must use the same unit. A request may favor either method, even after preparation.

Count how much cheaper the prepared method would be on each request where it would help. Keep a running total of those positive savings. When the next saving would bring the total up to the construction cost, prepare before answering that request. From then on, use the cheaper route each time. This is a version of the [ski rental problem](https://www2.mathematik.tu-darmstadt.de/~disser/pdfs/scripts/OnlineOptimization.pdf#page=9), where the duration of use is unknown.

For a range sum, one simple estimate counts the additions in a direct scan and the subtraction needed to answer from two prefix entries. Building the prefix table costs one addition per sample. The request endpoints provide all the information needed to quote the two routes before running either. No answer is computed twice to make the decision.

## What can actually be guaranteed

Suppose the integer quotes are exact, costs add independently and preparing once does not change future direct costs. With construction cost B greater than zero, the online rule costs at most 2 − 1/B times the cost of the best plan with advance knowledge. The comparison allows that plan to use a direct answer even after building. With free construction the rule is optimal. The [proof and examples](../benchmarks/queries/README.md) explain the assumptions, the tight worst case and what changes when estimates are imperfect.

The bound limits the price of uncertainty in the chosen units. It is possible to spend more than either fixed implementation would have spent on a particular stream. At the two-request construction threshold the arithmetic model charged the selector 16,385 units versus an optimum of 8,194. The [measured times](../benchmarks/queries/snapshot.json) were 215 microseconds for the selector against 50 for a direct scan. A Python prefix loop and an optimized built-in sum have different costs per addition.

## When to keep it simple

If all eight files receive many requests, preparing all of them up front wins. On the measured grid that took 1.210 milliseconds against 2.356 for the selector. If every file receives one request, a direct calculation wins. An online choice is most interesting when the volume of future work is uncertain, the cost of preparation is significant and some datasets get much more use than others.

Run `python3 -B benchmarks/queries/groups.py` for the mixture and `python3 -B benchmarks/queries/check.py` for the independent accounting tests. The checks cover 504,210 request prefixes, tight examples, cost estimation errors, state resets and failed preparations.
