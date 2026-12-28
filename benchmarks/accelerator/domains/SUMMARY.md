# A lookup table pays for every possible key

A byte has just 256 possible values. If a pure function always returns another byte, a program can call it 256 times, store the answers and translate whole blocks in one library call. The [byte terminal](../../../docs/tables.md) also supports deleting selected values, transforming intermediate results and refreshing answers when a setting changes. Declaring a range for a tuple of integer keys offers the same precomputation with more choices of output. The expected benefit depends on how much of that range the job will actually use.

## The reason to try it

After a first round of [99 application comparisons](../RESULTS.md), the teams reviewed the fastest code they had written for their own problems. They identified table lookup as the main mechanism in 34 cases and a supporting one in 14 more. Many of those specialists also used an arithmetic identity or a compact representation. A generic lookup can preserve the final answer without reproducing all those savings.

The [first test](PLAN.md) used fourteen synthetic workloads and two seeds. Seven transformed bytes. Four returned a tuple in request order. Three ranked positions. Alongside the 28 full streams we timed 26 separate first-frame jobs. Each method had to set up its state, process all changes and return every answer. The direct loop evaluated each position. A second implementation filled a dictionary on demand. A fourth was written for each task. Independent checks covered unused keys, changes, deletions, tied ranks and the entire output.

## A large win with a narrow meaning

On the 14 full byte jobs, the ratio of summed median times for direct mapping to the byte terminal was 24.79× on CPython 3.13 and 24.11× on 3.15. Against the faster of direct mapping and dictionary reuse on each job, the corresponding ratios fell to 3.34× and 3.60×. The byte terminal beat that stronger comparison in ten jobs on each build. All fourteen tailored solutions were faster.

One ASCII example shows how the baseline changes the story. Six blocks held 196,608 bytes. A direct Python mapping did 196,608 calls. The table and the dictionary each did just 256. The two approaches differed in how they assembled the results after each cache hit. In one 3.13 run the median times were 8.70 ms for the direct calculation, 2.58 ms for the dictionary and 0.11 ms for the checked translation. The specialized lowercase method finished in 0.059 ms. For an existing ASCII lowercase operation, use the built-in method. The reusable feature matters more when the transformation is specific to your program.

## What went wrong elsewhere

Every key must have a meaning even when nobody asks for it. A changing quote calculation needed just sixteen IDs out of 4,096. The full domain program made 57,344 first-stage calls across fourteen frames. A lazy dictionary made 219. Across all 28 full jobs the faster general control used about 38% and 40% of the table time. The headline byte gain would have given a misleading picture of the full experiment. The [complete report](RESULTS.md) includes the smaller jobs and each loss.

A [follow-up](../declared/RESULTS.md) checked which earlier applications could even promise a safe contiguous range within a 4,096-key budget. The reviewers offered 33 ranges. All passed on the exercised states, including 26 byte bounds. More than 2.7 million of 3.16 million frame and key combinations in the validation sweep had no actual request. These programs had to return tuples or ranked positions. None of the 132 streams beat the checked native integer engine with a full table on either interpreter.

Use a full byte table for long blocks with stable rules. Try demand-driven computation when only a few codes occur, a field change invalidates much of the domain or the job is very short. Compare setup and dispatch too. Both studies used one shared arm64 Mac and synthetic data. Neither determines the point where a different application's tradeoff changes.
