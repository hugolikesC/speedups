# One executable for four kinds of job

Can we keep a first-use advantage while combining four single-purpose programs? The command chooses its calculation from an explicit first argument. No sampling, tuning, saved index, background process or previous query is required. The algorithms and readers are those already selected for [tables](../query-command/SCREEN.md), [ranges](../range-command/SCREEN.md), [updates](../step-command/SCREEN.md) and [paths](../walk-command/SCREEN.md). The measured combined binary has SHA-256 `c085c12aaeea205e965c26293eff76fe4ca32f535e9d114f644b2ced94d54db5`. It was built on macOS arm64 with Go 1.27.5. Its source and [input commitment](RESERVED.txt) are fixed before opening the 24 reserved applications.

## Test plan

Each family has six fresh applications. The fingerprint covers the sorted list of SHA-256 hashes and relative paths of their 72 files. The directory codes are q13 for tables, q14 for ranges, q15 for updates and q16 for paths. Within each family use D, G, R, V, AA, AE in this order. Use seeds 972517 through 972540 inclusive in that order, fixed across sizes. Keep all supported jobs. Report any incompatible application or failure and identify reruns.

| Family | Short | Middle | Large |
| --- | --- | --- | --- |
| sum | 4 rows per table | 512, 64 or 20 rows | 2,048, 160 or 48 rows |
| ranges | Outer stop 4 | At least 25,000 terms | At least 2,500,000 terms |
| step | 12 updates | 200,000 updates | 2,000,000 updates |
| walk | 24 states, 3 queries, 6 steps | 2,048 states, 64 queries, 4,096 steps | 4,096 states, 128 queries, 16,384 steps |

The three table sizes are for two, three and four inputs respectively. For ranges take the smallest outer stop reaching the target. For paths the step count is the maximum request. Input types, validation and arithmetic match the single commands. A reference result must agree with direct calculation for each job. Any wrong output, error or omitted comparison prevents a complete pass.

## Timing

Run 72 jobs per pass with five shuffled blocks per job, once with CPython 3.13 and again in reverse order with 3.15. Use the same binaries in both passes and the installed portable [0.27.0 wheel](https://github.com/hugolikesC/speedups/releases/tag/v0.27.0). C is the combined binary, S the corresponding standalone native program, P the Python accelerator and D the application's literal Python code. Each process handles one request and exits. Include program startup, input reading and conversion, computation and captured output. Exclude installation, build, generating inputs, writing the shared file, parent-side correctness checks and tabulation. The OS may cache executable pages or files. A fresh process does not establish performance after a reboot.

Compute medians for each job and method. Divide the sum of competitor medians by the sum of C medians for the same jobs. Publish the total, each family, each scale, individual losses and raw times. The ambitious goal against P and D separately is at least 2× overall and no job more than 10% slower in either pass. Against S ask whether total combined time is within 10% of separate binaries on both passes, and report any family that misses this margin. The combined program offers convenience and potential space savings even if combining commands yields no additional speed. A separate application-specific comparison may follow. No claim about arbitrary code follows from these tests.
