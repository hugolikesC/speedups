# Performance reports

These short reports describe the workload, the actual comparison and the point at which extra machinery stops helping. The timings apply to the inputs and machines described in each report. A storage ratio, a measured CPU time and a simulated schedule answer different questions.

Start with [which speedups we would use again](best.md) for the strongest results and the alternatives that come close. The [earlier highlights](highlights.md) include narrow wins and counterexamples. [What can a universal speedup promise?](universal.md) explains the limits of speeding up arbitrary programs and what the experiments actually measure.

[Open the Speedups Galaxy vault](../galaxy/README.md) to browse 791 linked notes in Obsidian, compare studies and record a new test. The [first-run guide](../galaxy/first-run/README.md) covers the research through version 0.43.

## First-use commands and conditional calculations

- [Faster first commands across three Python versions](../benchmarks/accelerator/direct-launch/SUMMARY.md) counts import, execution and full process time for 24 commands, then repeats the test with the standard launcher loaded.

- [When smaller imports lose on time](../benchmarks/accelerator/guarded-steps/firststep/loading/SUMMARY.md) counts all 226 earlier jobs, including the extra work when a deferred compiler is needed.

- [Keeping the shortcut after a change](../benchmarks/accelerator/guarded-steps/firststep/patchwork/SUMMARY.md) follows the state across several repeating stretches, including a changed reading in a million bytes.

- [A million bytes, a handful of updates](../benchmarks/accelerator/guarded-steps/firststep/motifs/SUMMARY.md) shows why verifying and skipping a repeated input block can repay setup on a first request, and how a single changed byte stopped that proof.

- [FirstStep 0.2.0 and the value of a longer look](../benchmarks/accelerator/guarded-steps/firststep/segments/SUMMARY.md) traces two long cycles and a changing divisor through 11,280 measurements, including the cases where a ready Python solution still wins.

- [Five ways to skip work](../benchmarks/accelerator/guarded-steps/firststep/skips/SUMMARY.md) explains why a strong development result yielded only two repeated improvements over 0.1.0 on twelve new Mac jobs and five in Debian.

- [FirstStep and the cost of first import](../benchmarks/accelerator/guarded-steps/firststep/SUMMARY.md) compares 7,488 observations with ready Python solutions, standalone commands and prebuilt C.

- [One pass over a new file](../benchmarks/accelerator/guarded-steps/bytes/SUMMARY.md) compares byte scans over one million bytes of public source and synthetic data, with every first-use cost included after installation.

- [LoopRun on Mac and Debian](../benchmarks/accelerator/guarded-steps/first-process/native/hybrid/binding/ordinary/command/SUMMARY.md) compares 4,608 launches. The twelve new programs cleared the tenfold target over the better Python command on Debian and the twofold target over the previous translator on the Mac.

- [First-use results on Debian ARM64](../benchmarks/accelerator/guarded-steps/first-process/native/hybrid/linux/SUMMARY.md) pairs 9,216 observations with matching positions in three Mac studies. Six of ten long jobs beat installed C twice on each system, with opposite results for the totals.

- [Ordinary Python loops from source](../benchmarks/accelerator/guarded-steps/first-process/native/hybrid/binding/ordinary/SUMMARY.md) covers twelve new programs with checked integer state, full command timings, formulas and short-loop losses.

- [The first call through CPython](../benchmarks/accelerator/guarded-steps/first-process/native/hybrid/binding/SUMMARY.md) measures two interfaces to the identical engine, including complete command times.

- [First-use shortcuts and native execution](../benchmarks/accelerator/guarded-steps/first-process/native/hybrid/SUMMARY.md) tracks 6,048 launches, the jobs where StepFast beat installed C and losses to short Python formulas.

- [The value of a compiler you can throw away](../benchmarks/accelerator/guarded-steps/first-process/native/SUMMARY.md) tests StepRun against Python, installed C and the cost of compiling the same rule for a single use.

- [How three wins can pay for nine losses](../benchmarks/accelerator/guarded-steps/first-process/SUMMARY.md) compares two WebAssembly commands from launch, with 12 unfamiliar programs and 24 development examples.

- [What six observations can tell us about a million steps](../benchmarks/accelerator/guarded-steps/SUMMARY.md) follows a proved shortcut from a loaded program to a fresh launch in 24 simulations.

- [One formula operation for four kinds of planning](../benchmarks/accelerator/formula-sums/native/command/SUMMARY.md) compares nine-operation Packet with ordinary loops, the Python reader and tailored programs in two languages.

- [Which number tells us how long the loop runs?](../benchmarks/accelerator/ordinary-loops/single-count/SUMMARY.md) follows a cheaper decision across 384 cases and a repeat after a failed compatibility test.
- [When eight steps cost less than deciding](../benchmarks/accelerator/ordinary-loops/small-spans/SUMMARY.md) compares an earlier return to Python on 48 design programs and checks its cost across 192 others.
- [When the stop is a sum](../benchmarks/accelerator/ordinary-loops/range-lengths/SUMMARY.md) asks what changes when the program supplies a start and a length instead of two endpoints.
- [When the first shelf is ten billion places away](../benchmarks/accelerator/ordinary-loops/plain-sums/SUMMARY.md) compares the same 24 loops with two starting positions and shows what loading four fewer modules buys on a first call.
- [What the program already knows](../benchmarks/accelerator/ordinary-loops/plain-sums/transfer/SUMMARY.md) follows 24 new questions through the algorithms contributors chose. The wrapper accelerated none of them.
- [Why a billion is an awkward starting point](../benchmarks/accelerator/ordinary-loops/power-sums/SUMMARY.md) follows 22 missed sums to an exact calculation for large origins and higher powers.
- [When the best decision is to run the loop](../benchmarks/accelerator/ordinary-loops/small-calls/SUMMARY.md) measures the cost of declining 168 small calls and the effect on larger work.
- [Eight new programs took a shortcut](../benchmarks/accelerator/ordinary-loops/combinations/SUMMARY.md) revisits the six earlier misses, tests new programs and derives a way to count matching clock readings without scanning the cycle.
- [Why read the other functions?](../benchmarks/accelerator/ordinary-loops/modules/SUMMARY.md) separates time saved on source parsing from time saved on a complete Python launch.
- [Twenty-four programs and no shortcuts](../benchmarks/accelerator/ordinary-loops/field/SUMMARY.md) shows the cost of a failed attempt and what a programmer could still save by writing separate solutions.
- [Four shortcuts and a test that found none](../benchmarks/accelerator/ordinary-loops/routes/SUMMARY.md) compares two ways to write each calculation, the cost of trying a shortcut and the limits of recognition on other work.
- [Generator sums, changing quantities and remainders](../benchmarks/accelerator/ordinary-loops/expressions/SUMMARY.md) includes startup times, the cost of an unsuccessful attempt and 24 more varied programs.

- [Searching a folder for many terms at once](../benchmarks/accelerator/first-search/SUMMARY.md) compares repeated searches, multi-pattern methods and peak memory when nearly every term matches.

- [Speeding up a loop on its first call](../benchmarks/accelerator/ordinary-loops/SUMMARY.md)
- [One sum, four shortcuts](../benchmarks/accelerator/formula-sums/SUMMARY.md)
- [Follow the edges of a grid](../benchmarks/accelerator/grid-totals/SUMMARY.md)
- [Two schedules that switch every tick](../benchmarks/accelerator/lattice-sums/SUMMARY.md)
- [When the rate and the number of boxes both change](../benchmarks/accelerator/blended/SUMMARY.md)
- [When the formula costs more than the arithmetic](../benchmarks/accelerator/rounded/interface/readers/launch/SUMMARY.md)
- [The second copy of a request can be cheaper](../benchmarks/accelerator/first-command/combined/overlap/full/SUMMARY.md)
- [How to price a staircase in one calculation](../benchmarks/accelerator/rounded/SUMMARY.md)
- [A packet with eight operations](../benchmarks/accelerator/first-command/expanded/SUMMARY.md)
- [When two processes can run together](../benchmarks/accelerator/first-command/combined/SUMMARY.md)
- [When a fivefold gain saves only microseconds](../benchmarks/accelerator/first-command/fast-curve/SUMMARY.md)
- [One rate formula in a fresh process](../benchmarks/accelerator/piecewise/command/SUMMARY.md)
- [Calculate the overlap without stepping through every position](../benchmarks/accelerator/piecewise/overlap/SUMMARY.md)
- [Why two positions change the best algorithm](../benchmarks/accelerator/piecewise/short/SUMMARY.md)
- [One launch for 32 different calculations](../benchmarks/accelerator/first-command/packets/SUMMARY.md)
- [Combine four commands in one executable](../benchmarks/accelerator/first-command/SUMMARY.md)
- [Read a formula, check it and total changing rates](../benchmarks/accelerator/conditional-sums/SUMMARY.md)
- [Find exact branch boundaries without floating point](../benchmarks/accelerator/piecewise/SUMMARY.md)
- [Count time at each load using the changes](../benchmarks/accelerator/event-load/SUMMARY.md)
- [Read a graph and follow weighted paths](../benchmarks/accelerator/walk-command/SUMMARY.md)
- [Sum nested ranges in a new process](../benchmarks/accelerator/range-command/SUMMARY.md)
- [Advance a repeating schedule from a file](../benchmarks/accelerator/step-command/SUMMARY.md)

## Arithmetic statements

- [Turn a few assignment lines into one exact update](../benchmarks/accelerator/assignments/SUMMARY.md)

## Deterministic workflows

- [Follow a route once and answer many walks](../benchmarks/accelerator/workflow-steps/SUMMARY.md)

## One native table query

- [One table query before the program exits](../benchmarks/accelerator/query-command/SUMMARY.md)

## Integer ranges

- [Summing a stepped panel without counting every piece](../benchmarks/accelerator/range-sums/SUMMARY.md)

## Repeating schedules

- [When 200,000 updates cost less than a millisecond](../benchmarks/accelerator/periodic/SUMMARY.md)

## Complete batch commands

- [Comparing 3,439 documents in one command](../benchmarks/accelerator/sum-query/corpus/SUMMARY.md)
- [Can an ordinary Python sum repay its startup cost?](../benchmarks/accelerator/sum-query/SUMMARY.md)
- [Counting the rebuilds a bicycle shop could quote](../benchmarks/accelerator/expressions/SUMMARY.md)
- [A lighting calculation with a quintillion choices](../benchmarks/accelerator/cartesian/SUMMARY.md)
- [What if the answer is small and the join is enormous?](../benchmarks/accelerator/tree-join/SUMMARY.md)
- [How much can one program save on the first run?](../benchmarks/accelerator/fresh-process/SUMMARY.md)

## Scheduling independent work

- [How many workers should run at once?](../benchmarks/accelerator/work-queues/SUMMARY.md)

## Installable package

- [Rank a list by reading short key prefixes](../benchmarks/accelerator/rank-prefix/SUMMARY.md)
- [One extra result can make a ranking faster](../benchmarks/accelerator/rank-width/SUMMARY.md)
- [How 16 wins paid for 83 losses](../benchmarks/accelerator/rank-route/SUMMARY.md)
- [How much faster can one command return the right rows?](../benchmarks/accelerator/rank-launch/SUMMARY.md)
- [A fast first page and a costly delivery list](../benchmarks/accelerator/frontier/SUMMARY.md)
- [Why one more lamp needs four more checks](../benchmarks/accelerator/tie-boundaries/SUMMARY.md)
- [When row 146 settles a ranking of 2,048 awards](../benchmarks/accelerator/tie-specialists/SUMMARY.md)
- [Chains beat Radix in total and lost 51 of 72 individual jobs](../benchmarks/accelerator/native-ties/SUMMARY.md)
- [Why winning most sorting jobs still took more time](../benchmarks/accelerator/ties/SUMMARY.md)
- [How long does it take to index 500 notes?](../benchmarks/accelerator/one-shot/SUMMARY.md)
- [A 78-byte answer can take 43 milliseconds](../benchmarks/accelerator/vault-launch/SUMMARY.md)
- [How a native scanner indexed 2,003 pages in about four milliseconds](../benchmarks/accelerator/native-headings/SUMMARY.md)
- [When a first scan wins and prepared scans lose](../benchmarks/accelerator/heading-cases/SUMMARY.md)
- [Why the faster calculation finished later](../benchmarks/accelerator/lean/SUMMARY.md)
- [When does a first call pay for its own lookup table?](../benchmarks/accelerator/total/SUMMARY.md)
- [A faster way to find headings on the first pass](../benchmarks/accelerator/headings/SUMMARY.md)
- [When 4,224 links point to 1,633 pages](../benchmarks/accelerator/real-docs/SUMMARY.md)
- [A cheaper guess about which work to share](../benchmarks/accelerator/dual/SUMMARY.md)
- [Can the first job cover the cost of installing a wheel?](../benchmarks/accelerator/new-install/SUMMARY.md)
- [Skipping installation on a first run](../benchmarks/accelerator/no-install/SUMMARY.md)
- [Reusing work when every record is different](../benchmarks/accelerator/stages/SUMMARY.md)
- [Detecting repetition after the first block](../benchmarks/accelerator/portable-map/SUMMARY.md)
- [When the repeats arrive late](../benchmarks/accelerator/first-bundled/SUMMARY.md)
- [How much faster is the first answer after installation?](../benchmarks/accelerator/installed/SUMMARY.md)
- [How much is it worth to skip training?](../benchmarks/accelerator/on-demand/SUMMARY.md)
- [Why the order of a batch can erase a speedup](../benchmarks/accelerator/first-maps/SUMMARY.md)
- [A faster first frame still has to pay for loading](../benchmarks/accelerator/first-native/SUMMARY.md)
- [The cost of asking for statistics](../benchmarks/accelerator/imports/SUMMARY.md)
- [When can the first frame pay for itself?](../benchmarks/accelerator/first/SUMMARY.md)
- [Can the first answer arrive sooner?](../benchmarks/accelerator/startup/SUMMARY.md)
- [One accelerator for different kinds of repeated work](combined.md)
- [What if the fastest method is the one you already use?](../benchmarks/accelerator/baseline/SUMMARY.md)
- [One calculation, several ways to run it](../benchmarks/accelerator/streams/SUMMARY.md)
- [When a saved decision is worth loading](../benchmarks/accelerator/profiles/SUMMARY.md)
- [What local calibration costs across 99 workflows](../benchmarks/accelerator/selection/SUMMARY.md)
- [Why shifted windows made ordered edits faster and where specialists still won](../benchmarks/accelerator/edits/SUMMARY.md)
- [How 99 alternatives led to a test of delaying index construction](../benchmarks/accelerator/kernels/SUMMARY.md)
- [When compiling every input helped byte blocks and hurt sparse lookups](../benchmarks/accelerator/domains/SUMMARY.md)
- [When a checked integer pipeline beat direct calculation in 87 applications](../benchmarks/accelerator/integers/SUMMARY.md)
- [What a shared accelerator saved across 99 applications](../benchmarks/accelerator/SUMMARY.md) compares one composed program with four methods, including a specialist for each use case.
- [Choosing when to reuse work](adaptive.md) tests one selector across unrelated workloads.
- [Choosing when to share work on unfamiliar batches](../benchmarks/universal/SUMMARY.md) tests nine policies, including 18 selection batches and nine final batches.
- [Does one policy beat seven fixed loops?](../benchmarks/confirmation/SUMMARY.md) follows a locked choice onto sixteen new batches and three versions of Python.
- [How slow can reuse become?](../benchmarks/map-stress/SUMMARY.md) challenges methods E and F with expensive keys and exact hash collisions.
- [Finding the limits of automatic reuse](../benchmarks/map-limits/REPORT.md) shows how fixed sampling and expensive keys can backfire.
- [Capping the cost of very large keys](../benchmarks/map-guard/SUMMARY.md) compares a guarded prototype with the package and plain mapping.
- [How much reuse fits in a bounded cache?](tracked.md) measures the installable mapper with generous and tight limits.
- [Which answers survive edits?](../benchmarks/changes/SUMMARY.md) tests dependency tracking across twelve streams and reports a later stale answer.
- [Giving two algorithms a turn](race.md) bounds extra steps on a single request.
- [Measuring the cost of sharing a request](../benchmarks/independent-races/SUMMARY.md) compares 27 tasks against individual methods.
- [Deciding when to prepare an index](queries.md) studies one-off and repeated queries on separate datasets.
- [Testing setup on a parcel log](../benchmarks/queries/SENSITIVITY.md) checks how calibration and window lengths affect the result.
- [Sharing simultaneous reads](flight.md) covers independent calls, grouping and a plain worker pool.
- [Which SQL reads are worth sharing?](../benchmarks/flight-transfer/SUMMARY.md) holds the repeated request count fixed and changes what it costs.
- [Exact range queries](ranges.md) compares sorting, selection, histograms and a wavelet matrix.
- [Utilization from booking histories](intervals.md) compares clipped sweeps, sparse tables and blocks.
- [When saving 1,151 calls makes a program slower](../benchmarks/batched-cache/SUMMARY.md) checks a batch dictionary against the standard library.
- [Which result would you evict?](lookahead.md) separates guaranteed savings in calls from end-to-end time on edits.
- [Search under uncertain costs](uncertainty.md) tests whether a nominal bound survives independent variation and shared charges.
- [Faster exact planning](planning.md) separates improvements to the search solver from the cost of preparing the full distribution.
- [Protecting a favorite search order](../benchmarks/weighted-search/SUMMARY.md) gives sharp work guarantees and tests them on 338 files.
- [How informative is a sample?](../benchmarks/sampling/SUMMARY.md) bounds the extra work of deciding between a direct loop and a cache.
- [Which check should run first?](../benchmarks/filter-order/SUMMARY.md) compares automatic filter ordering with all six fixed orders on unseen batches and real source text.
- [Choosing when to index time windows](../benchmarks/interval-transfer/SUMMARY.md) tests when to pay for a local index.

The [paired comparison](../benchmarks/README.md) measures newer implementations alongside the original package on the same machine.

## Standalone experiments

- [Updating an ordered calculation after a batch of edits](../labs/aggregates/SUMMARY.md) · [Code and commands](../labs/aggregates/README.md)
- [Testing a rounding tolerance with 64 low bits](../labs/arithmetic/SUMMARY.md) · [Code and commands](../labs/arithmetic/README.md)
- [Counting and weighing records across many filters](../labs/bulk/SUMMARY.md) · [Code and commands](../labs/bulk/README.md)
- [Find records without storing every line position](../labs/byte_scan/SUMMARY.md) · [Code and commands](../labs/byte_scan/README.md)
- [Cascade makes repeated queries cheaper on a fixed table](../labs/cascade/SUMMARY.md) · [Code and commands](../labs/cascade/README.md)
- [When quick proofs save time](../labs/certificates/SUMMARY.md) · [Code and commands](../labs/certificates/README.md)
- [Advancing a simulation without replaying every step](../labs/clock/SUMMARY.md) · [Code and commands](../labs/clock/README.md)
- [How many I/O jobs should run at once?](../labs/concurrency/SUMMARY.md) · [Code and commands](../labs/concurrency/README.md)
- [A faster way to answer route questions](../labs/connectivity/SUMMARY.md) · [Code and commands](../labs/connectivity/README.md)
- [Sending the changes to a document](../labs/delta/SUMMARY.md) · [Code and commands](../labs/delta/README.md)
- [A ready queue cut pipeline time from 482 ms to 103 ms](../labs/dependencies/SUMMARY.md) · [Code and commands](../labs/dependencies/README.md)
- [Reuse Unicode records when a document changes](../labs/documents/SUMMARY.md) · [Code and commands](../labs/documents/README.md)
- [Faster exact spelling and catalog searches](../labs/edit_search/SUMMARY.md) · [Code and commands](../labs/edit_search/README.md)
- [Choosing exact thresholds for a changing inspection queue](../labs/evaluation/SUMMARY.md) · [Code and commands](../labs/evaluation/README.md)
- [When is it worth trying a shortcut?](../labs/gate/SUMMARY.md) · [Code and commands](../labs/gate/README.md)
- [Count shared bytes once, then test the shortcut](../labs/grammar/SUMMARY.md) · [Code and commands](../labs/grammar/README.md)
- [When only a few files change, how much work can a history scan skip?](../labs/history/SUMMARY.md) · [Code and commands](../labs/history/README.md)
- [Minimum and maximum filters for wide image windows](../labs/image_windows/SUMMARY.md) · [Code and commands](../labs/image_windows/README.md)
- [Fitting a high-precision mean into less memory](../labs/means/SUMMARY.md) · [Code and commands](../labs/means/README.md)
- [How much does a C loop save when Python has repeated work?](../labs/native_batch/SUMMARY.md) · [Code and commands](../labs/native_batch/README.md)
- [Jump through long integer recurrences](../labs/orbits/SUMMARY.md) · [Code and commands](../labs/orbits/README.md)
- [Choosing an implementation from real calls](../labs/portfolio/SUMMARY.md) · [Code and commands](../labs/portfolio/README.md)
- [Exact percentiles across overlapping windows](../labs/range_native/SUMMARY.md) · [Code and commands](../labs/range_native/README.md)
- [Search distinct blocks once, even when priorities disagree](../labs/ranked_search/SUMMARY.md) · [Code and commands](../labs/ranked_search/README.md)
- [Search a repeated document header once](../labs/records/SUMMARY.md) · [Code and commands](../labs/records/README.md)
- [Reuse work when a data pipeline changes](../labs/replay/SUMMARY.md) · [Code and commands](../labs/replay/README.md)
- [Faster BM25 search on local text](../labs/retrieval/SUMMARY.md) · [Code and commands](../labs/retrieval/README.md)
- [Faster batch packing under two resource limits](../labs/scheduling/SUMMARY.md) · [Code and commands](../labs/scheduling/README.md)
- [Search both ends and cover each position once](../labs/shared_search/SUMMARY.md) · [Code and commands](../labs/shared_search/README.md)
- [When does a streaming parser pay off?](../labs/streaming/SUMMARY.md) · [Code and commands](../labs/streaming/README.md)
- [Group repeating records without expanding their joint period](../labs/structured/SUMMARY.md) · [Code and commands](../labs/structured/README.md)
- [Fast-forwarding a binary tape program](../labs/tape/SUMMARY.md) · [Code and commands](../labs/tape/README.md)
- [Should this batch use threads?](../labs/threadmap/SUMMARY.md) · [Code and commands](../labs/threadmap/README.md)
- [Do the work once, deliver every result](../labs/tools/SUMMARY.md) · [Code and commands](../labs/tools/README.md)
- [Faster JSON validation when most of a record stays the same](../labs/validation/SUMMARY.md) · [Code and commands](../labs/validation/README.md)
- [When exact vector search can skip 99% of the rows](../labs/vectors/SUMMARY.md) · [Code and commands](../labs/vectors/README.md)

## Supplementary methods and workloads

- [Before changing the algorithm, check the seventeenth key](../benchmarks/batched-cache/cycle/SUMMARY.md)
- [When a compiled cache beats the built-in one](../benchmarks/batched-cache/native/SUMMARY.md)
- [When the bigger cache wins](../benchmarks/batched-cache/native/confirmation/SUMMARY.md)
- [Fixing a 37× slowdown on a cache stress test](../benchmarks/batched-cache/native/stress/SUMMARY.md)
- [Which edits justify checking previous work?](../benchmarks/changes/retest/SUMMARY.md)
- [When keeping the previous answer pays](../benchmarks/changes/validated/SUMMARY.md)
- [How much repeated work is hiding in an import?](../benchmarks/confirmation/G/SUMMARY.md)
- [When does a repeated calculation pay for its lookup?](../benchmarks/confirmation/H/SUMMARY.md)
- [Similar repeat rates, opposite results](../benchmarks/confirmation/N/SUMMARY.md)
- [When a file is cheaper to inspect than to hash](../benchmarks/confirmation/O/SUMMARY.md)
- [Three ways to map a pure function over a batch](../benchmarks/confirmation/R/SUMMARY.md)
- [What a faster ranking saves when the file arrives whole](../benchmarks/general/histories/SUMMARY.md)
- [Reusing an exact result by checking only the changed rows](../benchmarks/general/ideas/A/SUMMARY.md)
- [Finding exact checkpoints in a history of clipped updates](../benchmarks/general/ideas/AA/SUMMARY.md)
- [Indexing repeated group queries with bounded posting lists](../benchmarks/general/ideas/AB/SUMMARY.md)
- [Delaying cache key copies until a byte range looks reusable](../benchmarks/general/ideas/AC/SUMMARY.md)
- [Screening packed records with one byte per row](../benchmarks/general/ideas/AD/SUMMARY.md)
- [Predicting a rejection by counting checks from either end](../benchmarks/general/ideas/AE/SUMMARY.md)
- [Caching rejection decisions across branch boundaries](../benchmarks/general/ideas/AF/SUMMARY.md)
- [Reusing a result by validating the records a job actually read](../benchmarks/general/ideas/AG/SUMMARY.md)
- [Reusing a query result by tracking which cells it read](../benchmarks/general/ideas/AH/SUMMARY.md)
- [Watching one key while a bounded cache pauses](../benchmarks/general/ideas/AI/SUMMARY.md)
- [Replaying state cycles in a stream of repeated actions](../benchmarks/general/ideas/AJ/SUMMARY.md)
- [Sharing a scan across overlapping range queries](../benchmarks/general/ideas/AK/SUMMARY.md)
- [Budgeting lower-bound checks when the best choice can change](../benchmarks/general/ideas/AL/SUMMARY.md)
- [Choosing when to build an index with room for one version](../benchmarks/general/ideas/AM/SUMMARY.md)
- [Bounding failed comparisons in a cache for repeated byte sequences](../benchmarks/general/ideas/AN/SUMMARY.md)
- [Expanding byte records with a lookup table and bounded page reuse](../benchmarks/general/ideas/AO/SUMMARY.md)
- [Short-circuit evaluation with a budget for prediction errors](../benchmarks/general/ideas/AP/SUMMARY.md)
- [Reusing exact answers across a range of parameter values](../benchmarks/general/ideas/AQ/SUMMARY.md)
- [Reusing runs of unchanged pages across consecutive jobs](../benchmarks/general/ideas/AR/SUMMARY.md)
- [Validating cached ranges with a short journal of writes](../benchmarks/general/ideas/AS/SUMMARY.md)
- [Sharing a bounded checkpoint grid across overlapping views](../benchmarks/general/ideas/AT/SUMMARY.md)
- [Sharing a cycle index across requests of different lengths](../benchmarks/general/ideas/AU/SUMMARY.md)
- [Reusing cached prefix results when an edit stops propagating](../benchmarks/general/ideas/AV/SUMMARY.md)
- [Sharing one ordered scan across requests with different limits](../benchmarks/general/ideas/AW/SUMMARY.md)
- [When to build a shared index for an immutable snapshot](../benchmarks/general/ideas/AX/SUMMARY.md)
- [Sharing one computed prefix across different request lengths](../benchmarks/general/ideas/AY/SUMMARY.md)
- [Sharing one byte buffer across overlapping range requests](../benchmarks/general/ideas/AZ/SUMMARY.md)
- [Sharing one computation across ordered requests](../benchmarks/general/ideas/B/SUMMARY.md)
- [Sharing failed checks across rules with bounded speculation](../benchmarks/general/ideas/BA/SUMMARY.md)
- [Validating cached results in groups when preview lengths change](../benchmarks/general/ideas/BB/SUMMARY.md)
- [Reusing prefix scans after edits with deferred validation](../benchmarks/general/ideas/BC/SUMMARY.md)
- [When an edit leaves an ordered query unchanged](../benchmarks/general/ideas/BD/SUMMARY.md)
- [Reusing command blocks after edits with input guards](../benchmarks/general/ideas/BE/SUMMARY.md)
- [Reusing scan results when edits shift event positions](../benchmarks/general/ideas/BF/SUMMARY.md)
- [Sharing ordered replay across versions of an edited sequence](../benchmarks/general/ideas/BG/SUMMARY.md)
- [Skipping overwritten calculations in ordered updates](../benchmarks/general/ideas/BH/SUMMARY.md)
- [When to index overlapping ranges in an editable sequence](../benchmarks/general/ideas/BI/SUMMARY.md)
- [Caching ordered scans by source position and incoming state](../benchmarks/general/ideas/BJ/SUMMARY.md)
- [Reusing a packed scan result after insertions and deletions](../benchmarks/general/ideas/BK/SUMMARY.md)
- [Using one failed test to skip several ordered rules](../benchmarks/general/ideas/BL/SUMMARY.md)
- [Reusing ordered scans after edits and threshold changes](../benchmarks/general/ideas/BM/SUMMARY.md)
- [Reusing ordered scan results after an insertion or deletion](../benchmarks/general/ideas/BN/SUMMARY.md)
- [Maintaining the first match after insertions and deletions](../benchmarks/general/ideas/BO/SUMMARY.md)
- [When to combine byte lookup tables across several outputs](../benchmarks/general/ideas/BP/SUMMARY.md)
- [Summing daily balances from a verified repeating pattern](../benchmarks/general/ideas/BQ/SUMMARY.md)
- [Counting overlapping windows with one scan of the shared data](../benchmarks/general/ideas/BR/SUMMARY.md)
- [Skip a selector when the editable bits already agree](../benchmarks/general/ideas/BS/SUMMARY.md)
- [When to build a byte frequency table](../benchmarks/general/ideas/BT/SUMMARY.md)
- [Updating range sums from the edges of a moving window](../benchmarks/general/ideas/BU/SUMMARY.md)
- [Composing byte lookup tables across a batch of records](../benchmarks/general/ideas/BV/SUMMARY.md)
- [Ordering short-circuit checks by their first matches](../benchmarks/general/ideas/BW/SUMMARY.md)
- [Keeping the first match correct after a point edit](../benchmarks/general/ideas/BX/SUMMARY.md)
- [Sharing one immutable result across a verified batch](../benchmarks/general/ideas/BY/SUMMARY.md)
- [Validating cached results by alternating between writes and reads](../benchmarks/general/ideas/BZ/SUMMARY.md)
- [Skipping repeated actions while running totals change](../benchmarks/general/ideas/C/SUMMARY.md)
- [Reuse evicted values by deferring work on cache misses](../benchmarks/general/ideas/CA/SUMMARY.md)
- [Skipping repeated state transitions while preserving every output byte](../benchmarks/general/ideas/CB/SUMMARY.md)
- [Packing queued Boolean edits while preserving every intermediate answer](../benchmarks/general/ideas/CC/SUMMARY.md)
- [Budgeting backward liveness analysis for batch replay](../benchmarks/general/ideas/CD/SUMMARY.md)
- [Building a prefix index on the second scan](../benchmarks/general/ideas/CE/SUMMARY.md)
- [Caching block results by the identity of a live view](../benchmarks/general/ideas/CF/SUMMARY.md)
- [Reusing a filtered byte column as a lookup key](../benchmarks/general/ideas/CG/SUMMARY.md)
- [Bounding the cost of reordering Boolean checks](../benchmarks/general/ideas/CH/SUMMARY.md)
- [Deciding whether a changing total reaches a threshold](../benchmarks/general/ideas/CI/SUMMARY.md)
- [Reusing row results across edits, undos and branches](../benchmarks/general/ideas/CJ/SUMMARY.md)
- [Reusing one row to answer a Boolean query after edits](../benchmarks/general/ideas/CK/SUMMARY.md)
- [Learning cache keys from the fields a function reads](../benchmarks/general/ideas/CL/SUMMARY.md)
- [Skipping repeated transitions in deterministic byte streams](../benchmarks/general/ideas/CM/SUMMARY.md)
- [Reusing calculations across queued edits by tracking field reads](../benchmarks/general/ideas/CN/SUMMARY.md)
- [Skipping redundant tests in a decision policy](../benchmarks/general/ideas/CO/SUMMARY.md)
- [Indexing rows on the second visit during ordered searches](../benchmarks/general/ideas/CP/SUMMARY.md)
- [Caching results for byte ranges before slicing](../benchmarks/general/ideas/CQ/SUMMARY.md)
- [Gathering byte ranges with a strided buffer view](../benchmarks/general/ideas/CR/SUMMARY.md)
- [Reordering filters with at most one extra check per row](../benchmarks/general/ideas/CS/SUMMARY.md)
- [Reusing a cached answer across integer threshold changes](../benchmarks/general/ideas/CT/SUMMARY.md)
- [Reusing ordered results by tracing which tasks read each input](../benchmarks/general/ideas/CU/SUMMARY.md)
- [Sharing range scans across a short queue of edits](../benchmarks/general/ideas/D/SUMMARY.md)
- [Skipping overwritten work with backward liveness analysis](../benchmarks/general/ideas/E/SUMMARY.md)
- [Index an ordered search on the second visit to each row](../benchmarks/general/ideas/F/SUMMARY.md)
- [A two-interval cache for overlapping range requests](../benchmarks/general/ideas/G/SUMMARY.md)
- [Filtering packed columns with a shared list of row ranges](../benchmarks/general/ideas/H/SUMMARY.md)
- [Rechecking a failure that moves with an edit](../benchmarks/general/ideas/I/SUMMARY.md)
- [How local checks show a report is still correct](../benchmarks/general/ideas/J/SUMMARY.md)
- [Reusing immutable batch results by position](../benchmarks/general/ideas/K/SUMMARY.md)
- [Skipping pipeline stages with integer validity intervals](../benchmarks/general/ideas/L/SUMMARY.md)
- [Sharing results across regions of a dataflow graph](../benchmarks/general/ideas/M/SUMMARY.md)
- [Proving when an integer pipeline can skip ahead](../benchmarks/general/ideas/N/SUMMARY.md)
- [Sharing local calculations across distinct requests](../benchmarks/general/ideas/O/SUMMARY.md)
- [Reusing report rows across changes to one integer](../benchmarks/general/ideas/P/SUMMARY.md)
- [When to build a reverse index in an update pipeline](../benchmarks/general/ideas/Q/SUMMARY.md)
- [Reusing results from live rows when a cache is full](../benchmarks/general/ideas/R/SUMMARY.md)
- [Rebuilding only the output pages affected by a catalog edit](../benchmarks/general/ideas/S/SUMMARY.md)
- [Reusing failed checks when filters change](../benchmarks/general/ideas/T/SUMMARY.md)
- [Using shared intervals to skip unchanged pipeline decisions](../benchmarks/general/ideas/U/SUMMARY.md)
- [Stop pipeline recomputation when a layer returns the same values](../benchmarks/general/ideas/V/SUMMARY.md)
- [Invalidating cached results with two byte lookups per write](../benchmarks/general/ideas/W/SUMMARY.md)
- [Memoizing a calculation by the fields it actually reads](../benchmarks/general/ideas/X/SUMMARY.md)
- [Skipping scans of active keys with two progress thresholds](../benchmarks/general/ideas/Y/SUMMARY.md)
- [Sharing event log scans across historical reads](../benchmarks/general/ideas/Z/SUMMARY.md)
- [What survived three rounds of competition?](../benchmarks/general/replication/SUMMARY.md)
- [Recounting the edited words instead of the whole document](../benchmarks/general/wordcounts/SUMMARY.md)
- [When a fast JSON writer really helps](../benchmarks/objects/next/SUMMARY.md)
- [Can a checked writer beat a specialist?](../benchmarks/pipeline/accelerated/SUMMARY.md)
- [Two changes that made the checked writer faster](../benchmarks/pipeline/accelerated/next/SUMMARY.md)
- [When checking the work costs more than doing it](../benchmarks/requests/native/SUMMARY.md)
- [A smaller cache and a faster cache won different tests](../benchmarks/requests/native/wide/SUMMARY.md)
- [When reusing a file summary pays for finding the edits](../benchmarks/revisions/package/SUMMARY.md)
- [Keeping the best k items after scores change](../benchmarks/sets/package/SUMMARY.md)
- [How stable is the gain from reusing edited text?](../benchmarks/splices/repeat/SUMMARY.md)

## Additional workload tests

- [Can a file check stay fast after Python exits?](restarts.md) · [Run on a local Git repository](../labs/history/restart/README.md)
- [Does the Git shortcut work on other projects?](release-windows.md) · [Three release histories](../labs/history/restart/transfer/README.md)
- [Can the next commit be a surprise?](live.md) · [Run the streaming worker](../labs/history/live/README.md)
- [When every file changes](replacements.md) · [Generate controlled Git histories](../labs/history/live/churn/README.md)
- [A one-GiB job in a much smaller worker](live-next.md) · [Memory and timing evidence](../labs/history/live/next/limits/RESULTS.md)
- [Counting two bytes at once](bytes.md) · [Git sessions, buffers and primed files](../labs/history/live/next/scan/RESULTS.md)
- [A complete JSON document after every change](../benchmarks/record-output/SUMMARY.md) · [Methods and results](../benchmarks/record-output/README.md)
- [How far should an edit travel?](../benchmarks/graph-edits/SUMMARY.md) · [Methods and results](../benchmarks/graph-edits/README.md)
- [The shortcut was in the reply](../benchmarks/pipeline/SUMMARY.md) · [Methods and results](../benchmarks/pipeline/README.md)
- [Can yesterday's answer survive an edit?](../benchmarks/requests/SUMMARY.md) · [Methods and results](../benchmarks/requests/README.md)
- [A faster program before the first call](../benchmarks/imports/SUMMARY.md) · [Methods and results](../benchmarks/imports/README.md)
- [What happens when the input is already a dictionary?](../benchmarks/objects/SUMMARY.md) · [Methods and results](../benchmarks/objects/README.md)
- [Updating a complete answer after a small edit](../benchmarks/splices/SUMMARY.md) · [Methods and results](../benchmarks/splices/README.md)
- [Keeping a finite-state scan current after an edit](../benchmarks/automata/SUMMARY.md) · [Methods and results](../benchmarks/automata/README.md)
- [Reusing a computation when the only input is a fresh file](../benchmarks/revisions/SUMMARY.md) · [Methods and results](../benchmarks/revisions/README.md)
- [Keeping a live ranking exact after batches of changes](../benchmarks/sets/SUMMARY.md) · [Methods and results](../benchmarks/sets/README.md)
- [Reusing cycles across repeated actions](../benchmarks/runs/SUMMARY.md) · [Methods and results](../benchmarks/runs/README.md)
- [Finding the first minimum without scanning every interval](../benchmarks/lookups/SUMMARY.md) · [Methods and results](../benchmarks/lookups/README.md)
- [How a simple row cache beat an incremental tree](../benchmarks/shared/SUMMARY.md) · [Methods and results](../benchmarks/shared/README.md)
- [What happened when three different problems used one engine](../benchmarks/intervals/SUMMARY.md) · [Methods and results](../benchmarks/intervals/README.md)
- [Spending less time checking Markdown links](../benchmarks/paths/SUMMARY.md) · [Methods and results](../benchmarks/paths/README.md)
- [How far does the 223× result travel?](../labs/arithmetic/TRANSFER_SUMMARY.md)
- [Exact minimum and maximum filters for image windows](../labs/image_windows/TRANSFER_SUMMARY.md)
- [When a timetable change can skip route searches](../labs/replay/TRANSFER_SUMMARY.md)
- [What survives a change of corpus?](../labs/retrieval/TRANSFER_SUMMARY.md)

The [independent tests](../labs/CHALLENGES.md) include follow-up experiments and counterexamples. The [experiment catalog](../labs/README.md) lists the prerequisites and commands for running all checks.
