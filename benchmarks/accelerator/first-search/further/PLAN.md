# Can a second search design beat the three leading methods?

Compare 24 proposed changes to [the earlier selection](../RESULTS.md). The targets are the earlier winner BY and the next two methods, BH and AE. Give them the names Prior, Trie and Pairs here. A short letter code always denotes a new candidate in this directory, even when it reuses a previous letter code. Each method takes the same unindexed bytes and returns the complete bit matrix. The clock includes all preparation inside the call and stops when the matrix is returned.

## Before comparing time

- Check output shape, bits, padding, repeated terms, empty files, overlapping matches, input preservation and result independence against byte membership in Python. Retain a first failure per method and exclude incorrect implementations. Require all three earlier methods to pass.
- Use the 875 earlier checks, two groups of 192 command checks and all 268 timed inputs. Check every timed result outside the clock.
- Work on one logical Go processor, without an index, previous answer or application cache. Use seven shuffled blocks for each job and repeat with reversed order. Keep all individual times. File reads, question generation and verification are outside these timings.

## Choosing one method

Sum each method’s per-job medians from the first pass on all 172 known problems. These include 72 generated cases at three sizes plus 100 previously published searches on the project's own files. Each problem gets one contribution in nanoseconds. Choose the lowest total among the 24 new proposals with ties broken by source order. Report where it finished relative to the earlier three. Freeze the choice for all subsequent comparisons, even if the first method loses. Do not choose again by size.

## Test on separate data

Use 24 new [workloads](transfer) at four sizes, giving 96 additional jobs. Each workload must include both hits and misses. Measure the same eligible field on these jobs, report all methods' totals and evaluate only the choice made on known jobs.

| Files | Bytes per file | Terms |
| ---: | ---: | ---: |
| 24 | 2,048 | 16 |
| 128 | 4,096 | 96 |
| 128 | 8,192 | 512 |
| 64 | 16,384 | 1,024 |

For each size and for all 96 jobs together, compare the selected proposal to Prior and to the lowest of the three earlier medians on each job. Divide sums of medians, report wins, ties and losses, and require 1.10× in both passes for a gain against each control. Report individual reversals and the gap to the fastest new competitor. These synthetic jobs can test generalisation to different distributions. A gain here does not establish faster file I/O or program launch. Those require an end-to-end test.
