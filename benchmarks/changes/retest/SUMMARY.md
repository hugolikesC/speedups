# Which edits justify checking previous work?

A user opens a dashboard. One tile has no value. The data for that tile changes to 5 while the panel is closed. The user visits a detail page that shows 5. After some other tiles change, the panel reopens and shows the first tile as missing again.

This four-step example eliminated the leading adaptive method from our next test. Its saved copy of the panel and its cache for individual answers disagreed. The [original E](../E/README.md) updated one copy and trusted the other. We reproduced this on three Python versions. The [separate repair](P/README.md) passed five versions of the failure. We left it out of the timings.

## A failed primary and twelve secondary comparisons

We had [chosen E in advance](PLAN.md) based on the earlier twelve streams. The plan specified no substitute in case of a correctness failure. The first result of the retest is therefore a failure. Twelve remaining methods passed the original checks, an independent [new audit](Q/README.md) and [additional tests](audit/README.md) for layout changes, interleaved streams and stale values. We fixed their source hashes and the workload digests before opening twelve more streams.

The most useful result came from a fixed validation rule called [V](V/README.md). Each request stores the pairs of field names and values it used. If those pairs are all still present in the latest snapshot, it can reuse its answer. A field read while missing is recorded explicitly. Python can check a dictionary view against another in one subset operation. When the request list stays identical and only one field changes, each entry needs to check just that field.

The method still does work for every requested position. It retains the last read set for every distinct request, plus field names for missing and deleted values. It can lose badly on a stream of cheap requests that seldom recur.

## What the clock showed

On Python 3.15, across 24 observations, V took 36.70 ms versus 46.56 ms for direct execution. That is 21% less elapsed time across both seeds. Another method, B, took 36.85 ms. The difference is small enough that a repeat could switch the order. V had the lowest total on Python 3.10 and 3.13 too. The new workloads were unfamiliar to the method authors. We chose to highlight V after seeing the results.

V beat direct on just twelve observations. On one allocation stream it cut 2.44 ms to 0.35 ms, while evaluating build rules after frequent changes took 4.32 ms against 2.61 ms for direct evaluation. A system that knew the best of seven fixed approaches for each workload and seed could finish the whole set in 29.22 ms. V tied that choice four times and lost twenty. The totals are sums of medians. These comparisons include the first evaluation, updates, lookups and all output lists.

## A real source history

The [additional experiment](N/README.md) built navigation outlines and topic cards for twelve public revisions. Nine answers changed solely because a file that was missing on the previous lookup appeared. Comparing only the files that existed would miss these updates.

On the two tasks and both seeds, V took 6.99 ms against 25.84 ms for direct execution. Checking the same previous reads one by one took 7.12 ms. Almost all the benefit here came from reusing the work. The faster check itself made a smaller difference. W, a reverse index, took 7.00 ms and had a slightly better geometric mean. Neither approach clearly dominates on this evidence.

The [complete tables](RESULTS.md) show each stream, both seeds and all three interpreters, with links to every timed round. Each method starts cold and runs through every frame. Two warmups precede 24 measured calls. The order balances both position and immediate neighbors within a round. The published counts come from a separate instrumented pass. Two seeds on a single machine show repeatability on related inputs. They do not estimate the frequency of these patterns in a user's workload.
