# An integer pipeline that beat direct calculation in 87 applications

The strongest broad improvement came from narrowing the contract. Many jobs start with integer requests, look up changing fields, transform a score and return either every result or a few leading positions. A single [integer program](../../../docs/integers.md) can handle that sequence in Python or with an optional CPython extension. The same code covers a stable batch of product IDs and a changing leaderboard. It requires exact integers at each stage and a fixed set of field names. User callbacks still execute in Python.

## Where the time goes

The [first accelerator](../SUMMARY.md) could skip a lot of work. It also had to represent many different types, maintain more indexes and move intermediate results between stages. The integer engine can look up a complete answer by the incoming integer, check just the field values the calculation actually read and share a later transformation by raw score. A repeated batch can replay its answer. On traffic with many misses, the automatic strategy can temporarily bypass the indexes. A sample affects which route to take. Reuse still requires a valid answer for the actual request.

A direct calculation over all the ordinary examples needed 1,075,547 calls to each stage. The native program made 258,063 score calls and 104,801 postprocessing calls. Adverse inputs needed 840,345 score calls for 1,023,860 positions. Maintaining lookup tables, comparing dependencies and constructing complete results still cost time on those positions.

## The comparison

The [plan](PLAN.md) fixed ten methods and two fresh seeds for each of the same 99 public applications. Each application supplied ordinary and adverse inputs. Two versions of CPython on one shared arm64 Mac ran ten balanced scored passes per method after warm-up. This gives 79,200 measured whole-stream calls. Each includes creating the stream, converting updates and producing every requested result. A separate reference checked answers, including position order for ties. Unclocked passes checked work counters, and a replay regenerated the inputs and answers from pinned sources.

The native program beat direct calculation on both ordinary seeds and both builds for 87 of the 99 applications. Of those, 74 achieved at least a twofold geometric mean improvement per build while staying within twice the direct time on every adverse job. Nineteen won all eight comparisons. Against the earlier portable accelerator, the new path won all four ordinary comparisons in 96 applications. Its ordinary sum of job medians fell from 496 to 246 ms on Python 3.13 and from 504 to 239 ms on Python 3.15.

## When to keep the current code

Against the fastest of three general controls on each job, the native path won repeatedly in 70 applications. Yet their cumulative ordinary times were close. The control took 244 ms against 246 ms on 3.13, and 246 ms against 239 ms on 3.15. A few expensive losses outweighed many small wins on one build. Including each application's specialist and the original package narrowed the repeated wins to five. No application beat that strongest comparison in all eight conditions.

On adverse traffic the native method took 605 and 588 ms. Direct calculation took 535 and 514 ms. Building and loading the extension also costs real time. Compilation took roughly 229 to 603 ms per process in the [full results](RESULTS.md), separate from the stream figures. Reusing a trusted local build and keeping a process alive can spread those costs over many jobs. A short one-off calculation may finish before an extension is even ready to run.

The best fit is when the same integer IDs recur, changes affect relatively few answers and Python dispatch consumes a meaningful share of the original runtime. Test both ordinary and high-turnover cases against the best solution available to you. These applications share a design and a machine. Changing the seed tests another instance of that design.
