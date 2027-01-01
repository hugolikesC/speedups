# Transfer of the next first-use engine

## What will be tested

The planned [implementation](README.md) adds bounds for loop parameters, sums over changing divisors, exact advances to wrap events, long projected cycles evaluated through a native prefix, and coalescing of byte transitions that have the same effect on a given row. Compare the new engine against the [five-skip engine](../skips/README.md), the [released module](../README.md), and their respective commands, all on the same requests. Retain original Python, independent Python and dedicated checked and unchecked C controls.

We have not inspected the twelve new programs at the time of this plan. The checksum of their sorted checksum list is `9247daa4be849a95350c853dbff0218369cc68c93aef32cedf06bdbc78bc773c`. The contributor was asked for two long-period loops with additive results, two tasks with changing affine divisors, two irregular branch-heavy updates, two byte streams whose effects depend on a held state, two with possible saturation and two dense cases. The panel tests transfer in those areas. It does not estimate the distribution of performance on arbitrary programs. Use all twelve. Do not change the candidate after opening them. Retain every completed sample. On a wrong result stop, preserve the failed attempt and document any repair. Count an unsupported job as a loss.

## Data and methods

Use the earlier [timing harness](../request.py) for all five Python methods. Each sample runs in a fresh interpreter. The first answer clock times an import followed by one call in that same interpreter. Its inputs, program and search path are ready before the clock. Each pure Python timing charges only the computation of an already prepared function. The module clock includes loading, parsing, analysis, any code generation and production of a Python object. Report the call alone as a diagnostic. Do not substitute a second call. Never memoize a compiled input or output.

Whole-process measurements start before launch and end after output collection and exit. They include source and data reads. Run each of the three module versions, the two Python solutions, the corresponding 0.1.0 standalone tool, the earlier combined executable, the new executable and both dedicated C executables. All binaries are built before measurement and the earlier six are pinned to recorded hashes. The operating system may keep files in memory. Check signed arithmetic C before timing unchecked C. Require both trusted solutions to agree on every answer. Compare both the new module and the new command against that answer, with matching diagnostic work, and verify every timed output.

Time the twelve new M programs at 64, one million and four million iterations or bytes. Add F, H, J, K and L at one million as development groups. Each of 94 jobs gets three shuffled blocks of ten methods. Shuffle with seed 5729912. Reverse the job list and per-job order in the second pass. Keep the previous byte generator and seeds 34,155,921 and 60,714,929 plus zero-based position in numeric F,H,J,K,L,M order. Compare macOS and a Linux ARM64 VM on the same processor separately.

## Decision criteria

Use M at one million as primary. A baseline ratio is the sum of baseline medians divided by the sum of candidate medians. Within each job and clock, use the median of three observations. For the first answer use the paired sum of import and first call from each observation. The better Python score selects the lower of the two Python medians per job and clock. For a repeated win, the same problem must be strictly faster in both passes.

1. Require a ratio above 1.25 in each pass versus the five-skip engine, at least six repeated wins and at least two in each family. Score the first answer and the standalone command separately. Apply the same rules to the comparison with the original release.
2. Keep the Python criteria of a ratio above two in both passes with nine repeated wins, four or more per family. For tenfold breadth require two totals above ten and eight repeated individual gains above ten, at least four in each family.
3. Show 64 and four million separately along with each development group. Include both C comparisons, absolute times, worst regressions and individual results. A gain on a subset or an earlier development group cannot satisfy the primary test.
