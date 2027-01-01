# When five shortcuts meet twelve new problems

The extra proofs helped on problems we knew. The advantage mostly disappeared on the next twelve. **This build missed every primary threshold** in the [published plan](PLAN.md). We are keeping the engine, tests and data as an experiment. All runs returned the expected answer.

[Mac tables](TABLES.md) · [Debian tables](linux/TABLES.md) · [How to build](README.md) · [Short account](SUMMARY.md)

## The new problems at one million iterations or bytes

Every entry gives two pass ratios. Divide the sum of baseline medians by the sum of candidate medians. Above one favors the candidate. The adjacent count picks out the *same* programs winning twice, out of twelve. The reference engine is [FirstStep 0.1.0](../RESULTS.md). The candidate combines five [ways of skipping work](README.md) with an executable that accepts all three command languages.

| What is compared | Mac ratios | Both | Debian ratios | Both |
| --- | ---: | ---: | ---: | ---: |
| Earlier module / new module | 1.029, 1.013 | 2 | 1.018, 1.061 | 5 |
| After import, earlier / new | 1.022, 1.028 | 3 | 1.016, 1.068 | 7 |
| Original Python / new module | 13.323, 12.975 | 12 | 20.782, 22.744 | 12 |
| Better ready Python / new module | 7.502, 7.166 | 5 | 8.401, 9.293 | 6 |
| Earlier command / combined command | 0.933, 1.028 | 2 | 1.011, 1.014 | 3 |
| Better Python process / combined command | 4.398, 4.561 | 12 | 9.400, 9.864 | 10 |
| Dedicated checked C / combined command | 0.804, 0.802 | 0 | 0.590, 0.602 | 5 |
| Dedicated unchecked C / combined command | 0.746, 0.877 | 2 | 0.623, 0.597 | 4 |

For the primary first answer, we start with an installed module directory on the search path and the source and data in memory. Import and first call are timed together within a fresh interpreter. The ready Python functions are already defined. The better Python time is the lower median for each job and clock. A second set of clocks starts before process launch and includes input, output and exit. The C controls are compiled separately for each program before measurement. No method gets credit for installation time saved. The file cache may be warm.

A first answer from this module averaged 4.67 and 4.75 ms on the Mac, against 35.00 and 34.06 ms for the better ready Python. The corresponding Debian figures were 4.17 and 3.70 ms against 35.00 and 34.34 ms. Those means weight the expensive cases. Import alone averaged 0.89 and 0.88 ms on Mac, 0.22 and 0.19 ms on Debian. Each mean is over the twelve file medians.

## Gains that travelled

On the Mac only two problems repeatedly improved over the previous module. Both also improved in Debian.

- **[L1, calendar](unseen/l1.py).** Counting leap years and long ISO years changes the totals each year. The two counts never feed the calendar. Comparing the calendar fields alone exposes a cycle. Import and answer improved by at least 1.40× on the Mac and 2.14× on Debian. Independent calendar arithmetic still finished far sooner.
- **[L9, second distinct bid](unseen/l9.py).** Once the two highest possible values have appeared, the scan cannot improve either. The engine checked all 256 possible successor bytes before skipping the rest. On the Mac the call alone improved by at least 6.85× and the full first answer by at least 2.16×. A Python solution can ask directly whether the highest two values occur. In the worst Mac pass the new module still took 687 times as long as that alternative.

Against 0.1.0 the worst first-answer regressions were 1.155× the earlier time on Mac [L11](unseen/l11.py) and 1.131× on Debian [L4](unseen/l4.py). A joint total near one cannot establish that no job slowed down. Two passes do not resolve small effects.

## What changed between panels

| First answer vs 0.1.0, one million | Mac ratios | Both | Debian ratios | Both |
| --- | ---: | ---: | ---: | ---: |
| Earlier K, twelve programs | 1.505, 1.401 | 8 | 1.638, 1.549 | 9 |
| Earlier K ranges, six | 1.550, 1.371 | 3 | 1.550, 1.436 | 4 |
| Earlier K byte scans, six | 1.390, 1.492 | 5 | 2.099, 2.154 | 5 |
| New L ranges, six | 1.009, 1.005 | 1 | 0.994, 1.037 | 4 |
| New L byte scans, six | 1.074, 1.031 | 1 | 1.095, 1.125 | 1 |

On [K1](../unseen/k1.py) the changing row width is divided by a constant. Exact sums removed every individual iteration. The Mac first call after import improved by at least 45×. Several new problems vary the divisor itself, shorten no useful interval, or require more state than the small table permits. The expensive cases then dominate the time left. K helped design this engine and is a development check only.

The previous module and command each had to lose by a factor above 1.25 on both passes with six repeated losses including two from each family. Neither did. The better ready Python comparison required nine repeated wins with four per family and two totals above two. It reached only two range wins per system. Even at four million units, where the totals rose to 10.90 and 10.84 on Mac and 12.18 and 11.77 on Debian, just six files beat ready Python twice per system. At 64 units the module had zero repeated wins against ready Python. The standalone tool won all twelve at 64 against Python startup on both systems, a different cost.

## Reproduction

[Engine](https://github.com/hugolikesC/speedups/commit/af7ad7ed1093d01cdf15bbcbf3fb470a864efa3f) → [plan and frozen hashes](https://github.com/hugolikesC/speedups/commit/2f6879f10ceecfc9b15eb110f751688fa7a42547) → [opened panel](https://github.com/hugolikesC/speedups/commit/f58eb9970e07d7295bf76681e45ed276e20d24d1). The contributor targeted these classes of calculation. This is a transfer test within a restricted integer language. The Mac and its Debian ARM64 VM share one processor.

There are 106 jobs per pass, three blocks of eight methods, two passes and two environments. The [Mac](measurements) and [Linux](linux/measurements) records contain all 10,176 observations. Each run checks both trusted solutions, the checked C answer, the module and command diagnostics, and every timed answer. The 212 pairs agree across systems on the input, answer, route, work and schedule.

From this directory use [audit.py](audit.py) with assertions enabled. The tables mode needs only standard Python. Verify also runs the trusted source functions. The optional extension replays the recorded diagnostics.

~~~sh
python3 -IBS -bb audit.py tables --linux
python3 -IBS -bb audit.py verify --linux
python3 -IBS -bb audit.py verify --linux --extension local
~~~

To collect new data use [trial.py](trial.py) with the original module and command directories, the new build and a fresh destination. It requires the earlier binaries pinned in the original records and both C and Rust compilers. Keep the original measurements intact.
