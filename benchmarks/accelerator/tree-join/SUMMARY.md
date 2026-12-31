# What if the answer is small and the join is enormous?

A venue offers 64 choices in each of four categories. Every choice works with every other choice. A customer wants the number of packages and a total in which each package contributes the product of its four weights and a venue weight. The ledger has one venue row and 256 option rows. Listing every valid package would give 16,777,216 rows. The customer needs one.

We timed two SQL statements on those 257 input rows. One joined the tables and grouped the result. The other grouped the options before joining them. On the first pass the direct command took 4.79 seconds and the rewrite took 57.54 milliseconds. In the reverse pass the times were 4.64 seconds and 40.26 milliseconds. Those are speedups of 83.3× and 115.2×, including the time to start Python and load a fresh SQLite database.

## How four sums replace millions of products

Take two lists of options. The sum of every product of one item from each list equals the product of both sums. If the weights on one side are 3 and −3, the weighted total is zero, even when both rows match. Keep a count as well as a sum so cancellation never removes a real group.

The same idea works on a tree. Each child tells its parent how many valid selections are available at each key and what their products sum to. Once a parent row fixes the keys, the choices in different branches are independent. Multiply the counts, multiply the sums together with the parent weight and add the results for rows sharing an outgoing key. At the root, use the desired group label.

A link across branches could invalidate that independence. Returning the individual packages would also change the job. The method needs a question whose answer can be assembled from small summaries.

## A harder control

The compiled control builds lookup tables from the leaves up. It discards choices without a path to completion, visits each viable combination and adds directly into the result. It never stores a giant table of packages. The compiled reduction can skip those visits too. On the example above it took 10.86 and 11.97 milliseconds against 38.41 and 37.30 milliseconds. The gains were 3.54× and 3.12×. Which baseline you replace matters.

## What happened away from the showcase

We used 24 synthetic applications to select methods and reserved 24 more for the test. Each ran at three sizes. The application authors were asked to limit the number of matches so the conventional alternatives could finish. We kept seven controlled cases with known numbers of combinations separate. The largest of those is the venue example.

On the 72 reserved jobs, the compiled reduction beat the indexed control on 54 jobs in the first pass and 40 in the second. Dividing sums of per-job medians gave 1.156× and 1.032×. On the slowest relative case in the second pass the reduction took about 45% longer. This misses our target of at least a twofold gain at every size with no individual slowdown over 10%. The SQL rewrite and the direct statement were close in total on these jobs too.

With [rows already in Python](FUNCTIONS.md), the general reduction beat an indexed partial join on all 72 reserved jobs in both passes, by 12.52× and 11.84× overall. The 24 hand-written specialists led overall on the familiar jobs in both passes.

## What the first run includes

All 7,550 launches started a fresh process, read an input file and returned the full sorted result. The timer stopped after output collection and exit. Each method had five readings per file per pass. The order was reversed and Python changed from 3.13 to 3.15. Each answer was checked against exact arithmetic. Preparing the files, installing the program and checking output were outside the clock. System caches could be warm.

For the [raw results](RESULTS.md), compare both the wins and the losses. The [plan](PLAN.md) gives the arithmetic limits and the decision rule. The [example](README.md) shows how a positive count survives a zero total.
