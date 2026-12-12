# How close can one automatic method get to the best loop for each batch?

A program gets a list of items and a function to evaluate on every item. Sometimes a second copy of a job is expensive to run and easy to recognize. Sometimes a lookup costs more than the job. We tested whether a single policy can handle both situations without being told which one it faces.

Our [earlier experiment](../universal/SUMMARY.md) found that a method called E often beat a plain map. That comparison left a practical question open. Would a well-written loop with a single fixed strategy do just as well? We added a direct comprehension, bulk lookup and compact grouping, kept the other controls and [corrected](Q/README.md) a corner case in the cache counter. Seven fixed methods now compete with seven automatic methods. The current package runs separately as a reference.

## Choose once

We treated all 27 generated batches from the earlier test as familiar. We used two seeds and selected the automatic method with the best geometric mean relative to the fastest fixed method on each batch. K led on these development cases. We [published the choice](selected.json) before opening sixteen new batches from four contributors. No replacement was allowed after that point.

[K](K/README.md) keeps answers from its early timing probes. Cheap operations can run directly. A table can reuse scattered results. A repeating sequence can be copied in blocks after checking the repeated keys. A proposed period alone never licenses a copy. Equal keys must guarantee interchangeable answers and the calculation must be safe to skip.

## Two different decisions

Suppose a system on CPython 3.15.3 processes one of each new batch for each seed. Summing the 32 medians gives 30.006 ms for the faster direct loop on each batch. The best single fixed method across this mix was bulk lookup at 27.492 ms. K took 18.297 ms. That is 1.64× the throughput of direct evaluation and 1.50× that of the best single fixed choice. These totals emphasize the slowest jobs.

Now suppose someone can tell us the best of seven fixed methods separately for every batch, at no cost. That reduces the total to 17.426 ms. K lost every such comparison. Our primary measure gave every batch equal weight. The geometric mean of the fastest fixed time divided by K's time was 0.9223. A value above one would favor K. K won against both direct loops on eight of sixteen batches per seed, each time by over 10%.

A grayscale contrast calculation explains the tension. On the second seed, 2,048 tiles had just 32 distinct values. K evaluated 32 and took 0.096 ms, compared with 1.267 ms for direct evaluation. Bulk lookup took 0.086 ms. On a small batch of media labels, saving calls barely mattered. K took 1.42 times as long as the faster direct loop.

## How far it travels

On Python 3.10 and 3.13 the ratios of direct totals to K totals were 1.51 and 1.65. The geometric scores against the best fixed choice per batch were 0.9011 and 0.9055. Different automatic methods led on different interpreters. On four familiar source queries K cut the Python 3.15 total from 23.032 to 12.564 ms across two seeds. It gained on two queries and lost on two per seed.

The [complete tables](RESULTS.md) give every timing comparison and link the individual rounds. The [auditor](validation/README.md) checks call ranges, timing positions, neighboring methods and the exact ranking. Each median uses 30 timed calls. Fresh items are built outside the timer. Choosing a strategy and returning all answers are included. Repeated seeds on one machine give related observations. They cannot tell us the prevalence of each workload in other programs.

For a stable operation, time a simple fixed implementation on representative data first. An automatic decision earns its cost when the mix changes enough to defeat one fixed choice. Recheck it on cheap items, expensive keys and rare outliers. These tests give no guarantee on the cost of an unfamiliar input key.
