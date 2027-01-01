# A first answer directly from a Python loop file

**On the twelve new million-iteration problems, the faster of two Python commands took 6.37–7.28 times the LoopRun time on the Mac and 15.00–15.99 times on Debian.** All twelve improved twice on the Mac. Ten did so in the Linux guest. A C program compiled for each problem ahead of time kept the lower total at this length on both platforms.

[Try LoopRun](README.md) · [4,000-character account](SUMMARY.md) · [Decision rules](PLAN.md) · [Mac comparison](TABLES.md) · [Linux comparison](linux/TABLES.md) · [Mac records](measurements) · [Linux records](linux/measurements)

## Two different decisions

We fixed the [code and criteria](https://github.com/hugolikesC/speedups/commit/9fe2db28) before opening [panel H](https://github.com/hugolikesC/speedups/commit/a3366d99). A separate AI contributor wrote these twelve synthetic applications and independent Python controls for the supported language. We retained all twelve. The [earlier twelve](../applications) formed development panel G.

- **Primary question.** Can we more than double the speed of [the previous installed translator](../RESULTS.md) at one million iterations, with at least nine wins twice? On macOS we passed, with ratios of 2.297 and 2.371 and twelve wins twice. On Debian we won all twelve twice, but the ratios of 1.834 and 1.795 fell short.
- **Tenfold question.** Does the better Python command take over ten times as long in total and on eight or more individual files twice? The Mac missed both requirements. Only one file exceeded tenfold twice. Debian met both, with exactly eight repeated tenfold wins.

The difference between these outcomes matters. How much faster a native launcher is than another tool that loads Python, and how much faster its calculation is than a hand-written algorithm, are separate questions.

## Time to one answer on panel H

Mean milliseconds per file from process launch to exit. Each entry covers two passes, using the median of three launches for each method and job. Better Python is the lower of the two medians on each job. Installed means Instant Loop using checked bytecode for its generic translator. Fast C is an unchecked executable built before timing, after verifying the answer with checked C. Fresh C includes the Python translator, writing a new C source file, compiling it and running the executable at a new path.

| System | Iterations | Better Python | Installed | LoopRun | Checked C | Fast C | Fresh C |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mac | 8 | 36.34–41.49 | 40.21–50.06 | 11.44–13.24 | 11.93–12.12 | 11.47–12.91 | 583–614 |
| Mac | 1 million | 160.75–165.63 | 52.36–59.69 | 22.08–25.99 | 19.47–20.56 | 21.28–22.12 | 598–620 |
| Debian | 8 | 5.03–5.12 | 5.60–5.73 | 0.406–0.422 | 0.218–0.229 | 0.222–0.225 | 45–46 |
| Debian | 1 million | 110.72–113.14 | 12.97–13.24 | 7.07–7.38 | 6.54–6.69 | 6.43–6.73 | 53–54 |

At eight iterations LoopRun won all 24 G and H files against the better Python command twice on both platforms. The totals divided by LoopRun were 3.21 and 3.23 on macOS and 12.29 and 12.56 on Debian. Against prebuilt fast C the repeated win counts were two of 24 on the Mac and zero on Debian. Startup dominated many of these short jobs.

The largest ratios came from the one-off C comparison. At a million steps, fresh C took 23.84–27.08 times as long on the Mac and 7.25–7.59 times on Linux. On the Mac, launching and waiting for the just-created executable alone took 449–465 ms on average. On Linux that phase took 6.43–6.60 ms. We included the observed costs in full. The tables separate this phase from translation and compilation. They do not identify the cause of the difference.

## Which programs explain the result?

- The [managed forest](unseen/h4.py) advances through dry years and harvests. The proof covered 999,921 of one million iterations on each pass. This was one of four H programs that skipped more than 99% of the work on both inputs.
- The [pressure monitor](unseen/h3.py) skipped zero steps. The native loop still beat the stronger Python control by at least 12.42× on the Mac and 38.45× on Debian. It also beat fast C twice on both systems.
- The [royalty calculation](unseen/h7.py) has a hand-written solution using complete 37-day periods. LoopRun executed every iteration and took up to 1.59 times the better Python command on Linux. The [plotter](unseen/h8.py) shows a different limit. It skipped 994,332 steps and still lost to a better Python answer on one or more Linux inputs.

## Checks and boundaries

Each platform has 24 programs, two lengths, two passes, three repeats and eight timed methods, making 2,304 observations. Each pass uses its own seed. Pass two reverses both the job order and the order of the timed methods within jobs. We used the same programs, parameters, method order and compiler inputs on both systems. Independent answers, generated C digests, and reported work counts matched. The four categories of completed work always summed to the requested iterations. Timing includes the application file and the answering process. Installation of the generic tools is excluded. Filesystem pages may already be resident. A timing from one fresh process does not measure a cold boot.

Debian 13 ran on the same Apple Silicon Mac, with two virtual CPUs and 2 GiB of memory. The tests used CPython 3.15.3 and Apple Clang 21 on the Mac, CPython 3.13.5 and GCC 14.2 on Debian, and Rust 1.100.1 on both. The comparison varies multiple factors and provides no independent hardware replication. This is a restricted integer language with fixed resource limits. It cannot speed up arbitrary Python.

Use `python3 -IBS -bb audit.py verify` in this folder to replay the Mac references and `python3 -IBS -bb linux/audit.py verify` to replay the guest references and check alignment with the Mac archive. Use `tables` instead of `verify` for a faster check of the records. Supply `--command PATH` to replay the answers and counts with a local command. The [distribution build](release.py) adds a rejection for unusual control characters after an indentation review. It reproduced all answers and counts. Timing belongs to the [frozen build](build.py).
