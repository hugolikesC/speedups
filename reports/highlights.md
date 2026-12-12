# Which shortcuts are worth trying?

The biggest ratios in this project answer different questions. Some time a single decision on a pair of integers. Others time an entire workflow or a query after setup. The figures below come from local experiments on generated inputs. Each link gives the workload and a way to rerun it.

## Stop repeating a search

A [shared interval](../labs/shared_search/README.md) lets two search directions divide work. Either end can locate a match. A block that finds nothing is removed from the remaining interval. Searching a two-megabyte log with a late marker took 85.6 microseconds, against 1,011.8 for native forward containment. A missing marker took 1,068.0 against 1,064.6 microseconds, nearly even in this run. Searching independently from both ends had taken 2,112.6 microseconds on the miss.

This is the most transferable improvement within this family of searches. On late errors in a sorted sequence, the same scheduling idea beat the direct check by 9.21×. On a late set match it won by 7.21×. The result must be a yes or no. Finding the earliest match is a different problem. If the likely direction is known, use it. A native reverse search took just 34.5 microseconds on the late log.

## Recheck only the changed parts

[Structured validation](../labs/validation/SUMMARY.md) took 1.479 milliseconds of CPU time for 16 new inventory snapshots after learning from eight earlier ones. Full validation took 67.476 milliseconds, a 45.62× ratio. Each snapshot was different, but the large array toggled between two states. A moving edit yielded 35.75×. For 128 small, distinct telemetry rows, cold validation was slower than direct decoding.

A [41-step data pipeline](../labs/replay/SUMMARY.md) reduced compression calls from 288 to 65 across 18 runs. It could stop following a chain as soon as a changed input produced the same output. A full update took 119.47 milliseconds compared with 499.11 for rerunning everything. Caching only the compressor took 108.45 milliseconds. The smaller solution made sense when that one operation dominated.

## Exploit the structure of a calculation

A [fixed-point comparison](../labs/arithmetic/SUMMARY.md) can sometimes decide a rounding question using only the low bits of two large integers. On 12 pairs of 131,072-bit integers with a small tolerance, the CPU cost fell from 260.58 to 1.17 microseconds per decision. That 223× ratio applies to this narrow question. It says nothing about the time to produce the whole product. A middle threshold gave no useful gain.

An [image filter](../labs/image_windows/SUMMARY.md) found the minimum and maximum under 63 by 63 windows on a 384 by 640 buffer. Warm C execution took 0.109 milliseconds against 1.245 for a separable C baseline, a ratio of 11.44×. Building the native implementation can outweigh those savings on a single image.

## Decide automatically

The [batch selector](../benchmarks/holdout2/REPORT.md) found a 24.8× advantage over direct HTML decoding on one unseen workload. On the same number of inputs with the same number of repeats it lost when the expensive records were unique. It beat direct execution on six of eleven cases in both runs. Its only narrow win against the fastest fixed alternative disappeared on repetition.

For a stream of requests, [learning which method to call](../labs/portfolio/README.md) helped when the best algorithm changed with request size. On shuffled requests for the smallest entries in a list, the selector took 17.83 milliseconds against 26.76 for the best fixed method. A fixed method still won on membership checks and text searches.

The ratios above come from separate tasks and should never be multiplied. A practical rule follows. Match the baseline to the result you actually need. Include setup when you pay for it, measure a case that defeats the shortcut, then check unfamiliar inputs before adopting the change. The [universal speedup report](universal.md) explains what a general method can guarantee.