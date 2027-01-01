# Faster first answers from longer exact advances

**The new module improved over both earlier engines on the primary test.** The answer depends on the alternative available. The new module won against every original million-unit loop on both passes in both environments. Against the better of two ready Python implementations, it won on just six of twelve on the Mac and seven on Debian. It missed both Python breadth targets. The standalone tool passed its improvement test on Debian and missed on the Mac.

[Mac measurements and decisions](TABLES.md) · [Debian measurements and decisions](linux/TABLES.md) · [Short report](SUMMARY.md) · [Try it](USAGE.md)

## Twelve new tasks

For each comparison divide the sum of baseline medians by the sum of candidate medians. A number above one favors this engine. The columns labelled Both count the *same* tasks beating the baseline twice. The primary length is one million iterations or bytes on the new M panel. The [original release](../RESULTS.md), [five-skip build](../skips/RESULTS.md) and [new engine](README.md) were measured together. The earlier six binaries were identified by their previous hashes. There was no comparison between numbers recorded in separate studies.

| Baseline and candidate | Mac ratios | Both | Debian ratios | Both |
| --- | ---: | ---: | ---: | ---: |
| 0.1.0 module / new module | 1.511, 2.138 | 7 | 1.780, 2.552 | 8 |
| Five-skip module / new module | 1.495, 2.254 | 8 | 1.762, 2.570 | 9 |
| After import, five-skip / new | 1.711, 2.709 | 8 | 1.845, 2.712 | 9 |
| Original Python / new module | 22.233, 23.283 | 12 | 40.190, 39.863 | 12 |
| Better ready Python / new module | 10.799, 11.779 | 6 | 15.438, 15.636 | 7 |
| 0.1.0 command / new command | 1.100, 1.279 | 8 | 1.680, 2.374 | 9 |
| Five-skip command / new command | 1.021, 1.248 | 6 | 1.642, 2.376 | 8 |
| Better Python process / combined command | 4.592, 5.264 | 12 | 15.337, 16.019 | 12 |
| Dedicated checked C / combined command | 0.763, 0.956 | 1 | 1.080, 1.196 | 6 |
| Dedicated unchecked C / combined command | 1.137, 0.882 | 0 | 0.963, 0.949 | 5 |

The first five rows use an interpreter with source and input ready. Each module pays for its first import, reading the program, checking and executing it and producing a Python result. The third row excludes import for both five-skip and new engines as a diagnostic. The two ready Python solutions are already defined, and “better” takes the faster median separately for each job and clock. The remaining rows time launch through output collection and exit. The C executables were compiled separately for each problem before timing. The single new command accepts the three languages previously served by separate tools.

At one million units the Mac mean of per-program medians fell from 4.87 and 6.73 ms for 0.1.0 to 3.22 and 3.15 ms for this module. The better Python means were 34.83 and 37.09 ms. In Debian the equivalent figures were 3.80 and 5.42 ms for 0.1.0, 2.14 and 2.12 ms for the new module and 33.00 and 33.20 ms for better Python. The time for import alone averaged 0.90 and 0.87 ms on the Mac and 0.20 and 0.18 ms in Debian. We used the median of three paired import-plus-call intervals per program. Separate component medians need not sum to the paired median.

## Where the time went

- [M1, a scanning mirror](unseen/m1.py) and [M2, lighting a greenhouse](unseen/m2.py) repeat the controlling state every 10,403 and 13,505 updates respectively. Earlier attempts gave up before those repeats. The native loop can now check longer periods, even when output totals keep growing. On the Mac the gains over the released module were at least 3.91× and 2.81× respectively. Both independent Python solutions remained faster on the primary Mac comparison.
- [M3, padding records](unseen/m3.py) divides by a width that grows at every step. The new sum advances over whole intervals on which a floor quotient stays fixed. At four million widths the smaller Mac gain against the five-skip engine was 58× on the call alone and 10.77× including import. The independent Python function also grouped equal quotients, and still won the first-answer comparison.
- [M7, a film transport](unseen/m7.py) keeps moving between commands. A byte with no new instruction still changes distance and position. The new table counts such runs together when the common transition matches for every state. The new module took less than a sixth of the better Python time in both Mac passes.
- [M9, diagnostic codes](unseen/m9.py) can settle after a few hundred bytes. Proving there is nothing left to change helps against the previous module. Four library searches for the first positions remain far cheaper. In the worst primary Mac comparison this module took 249 times as long as the quicker Python solution.
- [M10, sensor jumps](unseen/m10.py) exposed the worst primary regression against the released Mac module. The new one took 1.115 times as long in the first pass. In Debian [M12, counting packets](unseen/m12.py) was the largest regression against 0.1.0, taking 1.145 times as long in pass two.

The predeclared improvement criterion was two totals above 1.25 and at least six repeated wins with two per family. Against ready Python the targets were two totals above two with nine repeated wins, or two totals above ten with eight individual tenfold improvements repeated. Each Python target also required four qualifying results per family. The Mac delivered only two repeated individual tenfold wins and Debian three.

## Secondary checks

- Against 0.1.0 the module won both passes on ten of twelve earlier K programs on Mac and eight on Debian. On L the counts were ten and ten. These earlier sets helped design the new engine.
- At 64 units there were zero repeated module wins against ready Python on either system. The standalone command beat the better Python process on all twelve twice per system. Those clocks include starting the interpreter.
- At four million units the better ready Python totals were 16.59 and 16.85 times the new module’s on Mac, and 19.23 and 20.99 times in Debian. The number beating that baseline twice stayed at six on Mac and seven in Debian.
- The prebuilt unchecked C comparison changed sign between the two Mac passes at a million. The candidate beat C twice on zero jobs on the Mac and five in Debian. On M3 at four million candidate widths in Debian, even unchecked C took at least 5.12 times the standalone command time.

## How to verify the evidence

The [plan and source hashes](https://github.com/hugolikesC/speedups/commit/d04ad81efba555ea03e0a9b85f7d3651032494f8) were published before [opening the programs](https://github.com/hugolikesC/speedups/commit/607ff06c3a250fb54bec23f6626f08ea3e230de4). These tasks target particular forms of integer program. The two environments use the same physical Apple Silicon machine. The OS may cache files. Build and installation times are outside all clocks.

Each pass has 70 distinct programs and 94 jobs. The [Mac](measurements) and [Debian](linux/measurements) files preserve all 11,280 observations from three blocks of ten methods, two passes and two systems. Both reference functions and the checked C program had to agree. Each timed result was compared with the reference, and command diagnostics with module diagnostics. All 188 pairs agree on inputs, outputs, methods and work counts.

Run these from this directory with assertions enabled. Tables mode verifies the stored measurements, inputs, order and generated reports. Verify also executes both trusted Python references. Add the rebuilt module to check the work counts too.

~~~sh
python3 -IBS -bb audit.py tables --linux
python3 -IBS -bb audit.py verify --linux
python3 -IBS -bb audit.py verify --linux --extension local
~~~

[Build and check](README.md) before the third command. To collect new results invoke [trial.py](trial.py) with pass number, 0.1.0 module directory, original commands, five-skip build, new build and a fresh destination. Exact comparison requires the earlier pinned binaries and both C and Rust compilers. The [packager](package.py) refuses to bundle binaries differing from either measured pass.
