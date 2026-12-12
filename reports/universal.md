# What can a universal speedup promise?

Imagine a tool that takes any correct program, runs on the same computer and always returns the same answer in fewer steps. A simple argument rules out that promise. Fix the computational model, a task with at least one correct program and one input. The step counts for all correct programs on that input form a nonempty set of nonnegative integers. That set has a least element. Give the tool a program that realizes it. If the tool really takes fewer steps, the original count was never the minimum.

This argument only rules out a strict improvement for every program on every input. It leaves room for large gains on a wide class of workloads. It also leaves room for an approach that occasionally loses if the cost of losing is small and understood.

[Hutter’s universal search result](https://arxiv.org/abs/cs/0206022) gives a different kind of guarantee. It compares a proof-searching algorithm with programs that have suitable proofs of correctness and running time. The bound includes a factor of five and additive terms. That is a theoretical comparison with a restricted class of competitors. It offers no immediate fivefold speedup for existing software.

## Three different questions

**Is the same work recurring?** The [batch selector](../docs/adaptive.md) can avoid expensive calls when equal inputs guarantee the same result. On two generated HTML workloads it skipped exactly 749 calls out of 1,024. The first workload fell from 9.19 milliseconds to 0.37 because the costly records repeated. The second went from 3.15 to 3.20 milliseconds because the costly records were unique. The [blind test](../benchmarks/holdout2/REPORT.md) beat ordinary mapping in six of eleven cases on two runs. Its one narrow lead over the fastest fixed alternative disappeared on the repeat.

**Will preparation pay off?** Building an index uses time and space before it saves either. The [query method](../benchmarks/queries/README.md) tracks the estimated savings of preparing data and postpones construction until enough demand arrives. On a mixture of eight datasets, one heavily used, it took 0.64 milliseconds against 1.67 for preparing everything. When all eight saw heavy use, preparing them in advance won. The proof applies to the quoted costs. A poor estimate can reverse a prediction.

**Which procedure should go first?** For an unfamiliar, one-off request, [algorithm portfolios](https://www.sciencedirect.com/science/article/pii/S0004370200000813) let multiple approaches compete for a result. The program must be able to pause and safely abandon each one. In a log search, giving both ends a turn found a late marker about twelve times faster than an ordinary forward scan. With no marker, searching the entire log twice was a serious disadvantage.

## Where to draw the line

The [step scheduler](../benchmarks/race/README.md) gives a precise bound on extra advances. Nine steps for the usual approach and one for a challenger allow at most one extra step per nine completed by the usual approach. The [time-based scheduler](../benchmarks/independent-races/README.md) instead measures how much each turn cost. A long, indivisible turn can overwhelm the budget. Its bound refers to the charges measured during that run. A separate run of either method alone can behave differently.

The practical question for any proposed shortcut is how much work it removes after paying for setup and deciding where to use it. Measure the original implementation, the best simple alternative and the automatic method on the same requests. Include a case that defeats the shortcut and rerun the winner on inputs its designer has never seen.

Our [wider test](../benchmarks/universal/README.md) reserves nine cases until a method has been selected on eighteen others. A separate set uses real source files in their usual order. These checks test transfer to unfamiliar work. Even a clean sweep would leave the mathematical limit at the top of this report intact.