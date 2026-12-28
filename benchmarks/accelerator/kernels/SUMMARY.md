# A search through 99 implementations changed a design decision

How soon should a program pay for a cache? A service might get one request and never see the same keys again. Or a user might keep editing one value while the same list is on screen. Building an index on the first call can be wasted work in the first case and exactly the right investment in the second. The [experiment](PLAN.md) asked 99 implementations to make this choice online. Each had to process the current request before seeing the next one.

## One interface and two comparisons

Each implementation received an item calculation, a second transformation, optional fields, a ranking width if needed and a capacity. It had to return the correct values in order or the winning positions with exact tie handling. Changes to one field could redirect a calculation to a different field. Two calls producing the same answer might therefore require different subscriptions for the next update.

Direct applied the callbacks at every position. Bounded maintained separate caches for final answers and transformed scores and checked observed fields after an edit. Each candidate ran with its own matched controls. The reference for the main ratio took the faster median on that particular stream. The choice used hindsight and had no time cost. A library would have to make a similar decision with limited evidence and charge for any work spent choosing.

All 99 passed the finite admission probes. These checks include complete answers and small-capacity cases. They cannot prove that a program respects its memory budget on every possible history. The [development screen](DEVELOPMENT.md) used twelve streams per implementation on each of two CPython versions. It crossed four operations with repetitions, disjoint requests and pressure from a working set larger than the cache.

## What survived a new test

BD led development. Its geometric mean ratio against the stronger control was 1.089× on Python 3.13 and 1.094× on 3.15. Six finalists then faced different functions, different input ranges and forty streams per build. The old leader fell to 0.849× and 0.847×. A ratio below one means extra time for the candidate. The result illustrates the risk of picking the largest number from many trials.

[AX](entries/AX/README.md) ranked first on the [confirmation panel](RESULTS.md). It saved an ordered prefix of keys and answers, waited for signs of overlap and could turn that prefix into an index if the relevant state had stayed fixed. When changed fields made earlier results uncertain, it discarded untracked answers. It could later retire the index after several poor frames. Its full-stream geometric means were 1.005× and 1.071×. Across the two builds it won 40 comparisons and lost 40 in 80 measured pairs. Its weakest ratio was 0.383×.

## Trying the idea in the package

A [second implementation](../deferred/_deferred.py) adapted delayed indexing to the checked portable integer API. It faced the existing engine in 18 applications on another seed. There were 36 ordinary and adverse streams plus six repeats at low capacities. We set four [conditions](../deferred/PLAN.md) before timing. They covered agreement, total costs, a majority of wins and a limit on the worst slowdown.

Delaying won 23 of 36 normal-budget comparisons on 3.13 and 21 on 3.15. The ordinary totals still rose, from 29.15 to 29.32 ms and from 27.37 to 28.03 ms. The worst cases took 3.28 and 3.03 times as long. Both builds missed the adoption threshold, so the portable engine kept its existing default. The [complete comparison](../deferred/RESULTS.md) preserves the favorable and unfavorable cases.

A high count of wins can hide a small number of expensive mistakes. For software that must serve many kinds of traffic, measure the cumulative cost, look at the tail and try the winning idea again inside the real interface. All the timings here came from a shared arm64 Mac. A new machine or application may put the dividing line elsewhere.
