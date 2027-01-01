# Verified repetitions can pay for their own discovery

**All four primary tests passed on both systems.** At a million bytes, the module cut total first-answer time by a factor of 2.80 on both Mac passes and 5.04 to 6.96 on Debian compared with [FirstStep 0.2.0](../segments/RESULTS.md). Nine of twelve new programs exceeded a tenfold gain against the better ready Python function twice on each system, with import charged. The inputs here are deliberately repetitive. A single changed byte in the test interior disabled this particular shortcut.

[Mac tables](TABLES.md) · [Debian tables](linux/TABLES.md) · [Short account](SUMMARY.md) · [How the method works](README.md)

## Million-byte repeats

Twelve new functions operate on an ordinary byte string. The input is a truncated repetition of a 17-byte word on the first pass and a 43-byte word on the second. No sizes, boundaries or preprocessed representations are supplied to the engine. Each comparison divides total baseline time by total candidate time. Higher than one favors the candidate. Both columns count the same programs winning on both turns. Each time is a median of three observations per job.

| Comparison | Mac ratios | Both | Debian ratios | Both |
| --- | ---: | ---: | ---: | ---: |
| 0.2.0 module / new module | 2.803, 2.801 | 12 | 6.959, 5.042 | 11 |
| First call after import, 0.2.0 / new | 15.167, 12.499 | 12 | 22.895, 14.103 | 12 |
| Literal Python / new module | 44.682, 44.055 | 12 | 219.684, 165.794 | 12 |
| Better ready Python / new module | 24.235, 23.888 | 11 | 104.802, 73.692 | 12 |
| 0.2.0 command / new command | 1.262, 1.190 | 10 | 3.503, 3.200 | 12 |
| Better Python process / new command | 5.363, 5.105 | 12 | 51.073, 46.737 | 12 |
| Dedicated checked C / new command | 0.971, 0.986 | 3 | 2.699, 2.688 | 12 |
| Dedicated unchecked C / new command | 0.981, 1.059 | 5 | 2.144, 2.000 | 12 |

The main module measurements include a first import and one call in a fresh interpreter with the directory, source and bytes ready. We use the median of the paired sum. After-import figures exclude the loading interval from those same calls. Pure Python functions are already defined. The quicker median of the literal and independent Python implementations is selected separately per job and clock. All command comparisons include launch, source and file reads as applicable, output collection and exit. Installation and prior compilation of all programs, including the dedicated C controls, are outside both clocks.

### What paid for the speedup

The finder verifies equal slices. A second check must establish how the rule behaves across those copies. In the first pass, three programs repeated their complete state and nine used a polynomial proof. In the second, two repeated their complete state and ten used a polynomial proof. Of 12 million updates per pass, 11,998,855 and 11,996,871 were skipped. Both systems agreed exactly. Every byte in the verified region still had to be checked.

On the Mac, 0.2.0 averaged 2.835 and 3.012 ms per first answer. The new engine averaged 1.011 and 1.075 ms. The import alone averaged 0.884 and 0.912 ms, so even a large reduction in the cost of applying the rule has a smaller effect on the first answer. In Debian the new means were 0.257 and 0.381 ms with imports averaging 0.184 and 0.248 ms. These means are over per-program medians. The component medians need not add up to the paired median.

[Grain measurements](unseen/n1.py) accumulate both a mass and a moment that depends on position. The moment can grow quadratically across copies. [Ordered event counts](unseen/n4.py) can depend on earlier pairs. Identical bytes do not imply identical contributions. The engine checks an actual starting state and verifies all the operations in one symbolic copy, including the way it changes that state. It can decline the jump if a future branch or intermediate signed result cannot be certified.

## Where it stops helping

| First answer, 0.2.0 / new | Mac ratios | Both | Debian ratios | Both |
| --- | ---: | ---: | ---: | ---: |
| Repeated word | 2.803, 2.801 | 12 | 6.959, 5.042 | 11 |
| Four-million repeat | 4.903, 5.884 | 12 | 14.810, 15.038 | 12 |
| Mixed ends | 1.897, 1.845 | 11 | 3.326, 2.599 | 11 |
| One changed byte | 0.940, 1.039 | 3 | 1.000, 1.001 | 4 |
| Uniform bytes | 1.055, 0.982 | 0 | 1.021, 1.005 | 3 |
| Short input | 1.026, 1.037 | 4 | 1.003, 0.970 | 3 |
| Earlier programs | 1.930, 2.001 | 17 | 4.130, 3.707 | 17 |

The earlier panel has eighteen programs. All other rows have twelve. Short uses 64 uniform bytes. Mixed keeps a long repeat between unrelated ends. Damaged flips a single bit inside one copy. Uniform uses the earlier pseudorandom generator.

- **One altered byte.** The module skipped zero updates through the repeated-block rule in both damaged passes. The earlier total divided by the new one was 0.940 on the first Mac pass, so we flag the cost under the [0.95 rule](PLAN.md). The new time was about 6.4% higher. The other pass reversed direction. Neither uniform pass produced a repeated-block jump or crossed the cost threshold.
- **Shortcuts already available.** On [N4](unseen/n4.py) Python can find cart events directly and count events between them. Its faster implementation beat the new first answer by up to 3.04× on Mac. On [N10](unseen/n10.py) the earlier module already has a table for parking prices. The new one took 1.72× its time on the second Debian pass. The route alone cannot establish a gain.
- **Length.** At four million repeated bytes the better Python solutions took 71.71 and 87.40 times the new module's total time on Mac and 300.44 and 297.48 times in Debian. The factors over the earlier module were much smaller. The dedicated unchecked C executables took 1.22 and 1.20 times the standalone engine's total on Mac, with only five repeated wins for the engine. In Debian they took 3.42 and 3.53 times as long, with twelve repeated wins. The controls execute the specified per-byte computation. Neither Python nor C was given a hand-written solution specific to periodic data.
- **Transfer.** This tests twelve new programs on two constructed words, shared within each pass. The result says little about the frequency of such words in real files. Other streams can require looking for a new region after each break. All short inputs lost to ready Python twice on both systems.

## Verification

The [plan and frozen candidate](https://github.com/hugolikesC/speedups/commit/17027f039623543291d030d9afe2ded0108d50db) preceded [opening the twelve programs](https://github.com/hugolikesC/speedups/commit/3372467f14e80c11add4f1e7490a0bfa909bade2). The primary test over 0.2.0 required two ratios above 1.25 and eight repeated wins. Eleven individual call-only gains exceeded tenfold twice in each environment. The [decision table](TABLES.md) applies separate thresholds for Python first answers. The systems are macOS and a Debian ARM64 guest sharing a processor. OS file caches may be warm.

The [Mac](measurements) and [Debian](linux/measurements) records contain 8,640 observations. Each pass uses 90 jobs and three blocks of eight methods. The second pass reverses both schedules. Both Python solutions, the checked C result, module and command diagnostics and every timed answer must agree. The [audit](audit.py) checks the previous binary hashes, generates inputs, validates source hashes and timing records, and compares all 180 cross-system pairs. Use assertions and a complete checkout.

~~~sh
python3 -IBS -bb audit.py tables --linux
python3 -IBS -bb audit.py verify --linux
python3 -IBS -bb audit.py verify --linux --extension local
~~~

The second command runs the trusted references, and the third replays work counts after a [local build](README.md). The [collection program](trial.py) takes a pass number, the pinned 0.2.0 bundle directory, the local build and a fresh destination. Keep the recorded samples intact.
