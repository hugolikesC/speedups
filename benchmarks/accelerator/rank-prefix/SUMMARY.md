# Rank a list by reading short key prefixes

A fibre crew wants a list of splices in order of exchange, cabinet, tray and strand. Those first three pieces of information fit into a few bytes. We packed a short description of that key into a machine word. On this example the new method took 6.98 milliseconds against the fastest alternative’s 13.02 on Python 3.13. On Python 3.15 the times were 8.67 and 15.83. Each total covers fifteen requests across three list sizes.

## What a prefix can tell you

Imagine two labels starting with B and D. We can put the first before the second without consulting the rest of either label. If both start with B, another character might decide. With a short enough byte string we can put the whole key in one word. A length tag distinguishes keys that differ only by a zero at the end. That matters when working with binary identifiers.

The method, Fanout, looks at up to seven leading bytes or text characters. When two descriptions differ, the order must agree with the original keys. Some descriptions intentionally leave the answer open. Longer strings can share their first seven characters. A character beyond the single-byte range can also obscure a distinction. The method returns to the original objects to resolve those cases.

For a large group, the program counts how many rows fall in each part of the range. It moves them into those ranges in their original order. To return the first 512 rows, it can skip further work inside ranges lying wholly beyond position 512. Within a range that crosses the cutoff, it keeps every contender. Equal primary keys may require a second field or a computed value. Equal pairs preserve input order.

## Does the extra memory pay for itself?

[The previous method](../rank-width/SUMMARY.md) spent time merging whole columns of text. Fanout can use two arrays of entries and up to eight levels of counters to avoid many comparisons. Counting and moving records still costs time. The program keeps the earlier heap for very small requests and the integer path for eligible numeric keys.

We compared six methods on 24 independently prepared applications, with 1,024, 4,096 and 8,192 records each. The five intermediate requests asked for 65 rows or an eighth, a quarter, half or three quarters of each list. The two extra limits of 16 and the full list checked behavior outside the scored range and had no effect on the primary decision. We chose one control for the entire set. Getters, a compiled method with its accessors ready, was fastest among the five alternatives on both builds.

Across 360 requests it took 213.61 milliseconds on Python 3.13. Fanout took 187.63, a ratio of 1.1385×. On Python 3.15 the times were 229.18 and 195.79, a ratio of 1.1706×. This cleared the [target of 1.10×](PLAN.md) twice. Fanout was faster than that fixed control on 302 requests in each build. For byte keys the ratios against the best fixed method in that subset were 1.2622× and 1.3173×. For integers the gains were below half a percent.

## A reason to keep the other choices

Rail departures already arrived in strictly descending order by minute. The earlier Width method can recognize that pattern and reverse the entire list while preserving the required ordering. Fanout lost all fifteen comparisons with it on each build. On Python 3.13 it took 1.69 milliseconds against 0.73. A software issue tracker with normalized component paths also lost all fifteen comparisons against Getters on both builds.

For a new workload, keep a sample in its usual order. Include repeated keys around the last place you want to return. Compare your fastest existing method with the new one, then check the identities of all returned rows. Try a second sample in reverse order.

The [tables](RESULTS.md) sum medians of twelve calls per request. Every one of the 72,576 timed calls produced the right objects. The timer included the output tuple with inputs already in memory. Both Python versions ran on one Apple Silicon machine.
