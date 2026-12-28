# When a saved decision is worth loading

Suppose a service already measured two ways to handle a job. A later worker can either run the original code, load the saved choice or repeat all the trials. A worker that still has the original plan can call it directly. We tested these four paths on three small applications and kept separate accounts for the initial calibration, saving the decisions and serving new jobs.

A [profile](../../../docs/tuning.md) is a short sequence of JSON bytes. It carries a revision, the grouping mode and a method name for each observed label. The caller supplies actual functions when loading it. There is no stored result for a future input. The library checks the revision and method names and can compare every new accelerated answer against the reference. A matching name does not establish that the code behind it still does the same thing.

## Three workloads

The first task folds short ASCII headers to lowercase. Python already supplies a fast built-in operation. On both builds, the tuner kept it. A 40-byte request took about 0.13 to 0.15 microseconds by itself. Making a fresh plan from the 111-byte saved profile and then calling that very same function took about nine microseconds. Skipping training helped compared with fitting the plan again. Simply calling the built-in was much faster.

The second task converts sensor readings. It applies an offset, rescales values and drops a special code. One implementation visits each byte in Python. Another builds a translation table for all 256 possible codes and uses a bulk operation. The selector divided examples into packets below 1,024 bytes and larger blocks. On both builds it chose the original function for packets and the table for blocks. Both short packets lost time when the caller restored the plan. Both large blocks gained enough to cover those losses.

With one each of 32, 96, 7,168 and 16,384 bytes, the ratio of reference time to restored time was 13.987× and 14.127× after training. Those numbers include a fresh load on every job. With ready examples, fitting and saving once cost about ten milliseconds. The projected payback point was four complete cycles on both builds. Adding the cost of generating examples moved the second build to five cycles.

The third task priced orders. It used changing rates and trained only on requests that repeated many product IDs. The selector chose the integer engine. When IDs continued to repeat, a restored plan took roughly half as long as the plain calculation. On high turnover the same plan took more than three times as long. Two jobs of each type left the combined workload slower than the reference. Reusing a decision can preserve an expensive mistake just as easily as it preserves a useful one.

## What was inside the timer

The [plan](PLAN.md) fixed training inputs, separate test data, comparisons and calculation rules before measurement. The [tables](RESULTS.md) show each job, its selected method and its losses. Median loading times ranged from 6.104 to 8.479 microseconds over the six task and interpreter combinations. Each estimate used eight in-memory probes. Whole-job measurements also counted computation, any needed table or stream construction and releasing the temporary plan. We excluded process startup, imports, disk access and transport. A real worker can have other costs.

The two builds were CPython 3.13.18 and 3.15.3 on one arm64 Mac. The [recordings](README.md) include the exact saved bytes and the timing samples used to make every choice. Replay verifies decisions and complete answers without claiming to reproduce elapsed times. The examples are synthetic. A caller with different data should keep a direct baseline, try a new mix and check how long each worker stays alive. If the original plan can remain available, retaining it usually avoids a load altogether. The first question for a short command is whether it runs enough similar jobs to justify even a one-time calibration and the first save.
