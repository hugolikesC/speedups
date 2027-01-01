# First use on Debian ARM64

**The savings from the direct Python binding and from translating long loops survived the move to Debian. The result against prebuilt C changed.** On ten long simulations, six programs still beat C twice. On this system the four remaining programs cost enough to give C the lower total. The two platforms used the same physical chip.

[Design](PLAN.md) · [4,000-character account](SUMMARY.md) · [Rule measurements](TABLES.md) · [Binding measurements](../binding/linux/TABLES.md) · [Loop measurements](../binding/ordinary/linux/TABLES.md) · [Verifier](audit.py)

## Three comparisons repeated without retuning

Each cell gives two ratios of summed per-job medians, in pass order. Each median covers three fresh launches. A value above one favors the method on the right. The binding rows use time from import through answer inside a fresh interpreter. All other rows cover process launch to exit.

| Earlier method / candidate | Work per program | Mac arm64 | Debian arm64 | Linux wins on both passes |
| --- | ---: | --- | --- | ---: |
| StepRun / StepFast on F | 1 million | 1.044, 1.147 | 1.330, 1.399 | 7/10 |
| Better Python / StepFast on F | 1 million | 6.40, 6.93 | 17.12, 17.61 | 10/10 |
| Better Python / StepFast on F | 10 million | 15.11, 16.00 | 20.11, 20.56 | 9/10 |
| Unchecked C / StepFast on F | 1 million | 0.948, 0.953 | 0.827, 0.859 | 4/10 |
| Unchecked C / StepFast on F | 10 million | 1.168, 1.216 | 0.983, 0.965 | 6/10 |
| ctypes / direct extension on A–F | 8 | 5.25, 5.55 | 15.16, 15.06 | 54/54 |
| ctypes / direct extension on A–F | 1 million | 1.76, 1.77 | 1.61, 1.56 | 54/54 |
| Ordinary Python / Instant Loop source on G | 1 million | 2.78, 2.98 | 9.03, 9.65 | 12/12 |

### Rules and C

[StepFast](../README.md) tries to prove blocks of updates before compiling the remaining work. [StepRun](../../RESULTS.md) compiles from the start. On the ten programs in F at a million updates, the original requirement of a ratio above 1.10 twice held on Debian and failed on the [Mac](../RESULTS.md). On Debian, six of ten also cleared tenfold twice against the better of two Python commands, meeting the separate breadth test at this size. Against ready Python inside an interpreter, the earlier ctypes route cleared tenfold in total on both passes (10.31 and 10.36), but won only four files twice. This missed the separate requirement of six individual tenfold wins. See the rows for ready Python in the [full table](TABLES.md).

At ten million updates, the Linux mean of per-file medians was 34.38 and 35.35 ms for StepFast against 33.79 and 34.10 ms for unchecked C. Each C program was compiled for its own rule ahead of time. The [mosaic](../unseen/f4.py) took as much as 4.78 times the better Python command and 3.38 times unchecked C. Across every size in A–F, StepFast won 244 of 252 command comparisons with the better Python implementation and 69 with unchecked C. The same counts on the Mac were 252 and 76. These counts include two seeds per size.

### The cost of loading the Python interface

Across 54 rules, import through first answer at eight updates averaged 0.183–0.190 ms for the direct extension and 2.76–2.87 ms for the previous binding. All 54 improved more than fivefold twice, clearing the target of 45. Including process startup and shutdown reduced the advantage to 1.70–1.72×. A Python function already in memory took only about 0.005 ms and won every tiny call.

At one million updates the direct interface reduced first-use time by 36–38%, above the required 20%. The ratio after import was about 1.015. Both interfaces call the same library. The [Mac measurements](../binding/RESULTS.md) show the same concentration of savings at setup.

### Ordinary Python range loops

In the [twelve G programs](../binding/ordinary/applications), a million steps took about 118 ms per original Python command and 12–13 ms with source translation. The twofold target and nine repeated wins held on [both platforms](../binding/ordinary/RESULTS.md). Against the better Python method per file, the Linux ratios were 5.87 and 6.10 with five repeated wins. The tenfold breadth test failed. At eight iterations all twelve original commands beat the translator on Linux.

## What the repeat can establish

The guest used Debian 13, two virtual CPUs and 2 GiB of memory on the same Apple Silicon Mac. CPython 3.13.5 and GCC 14.2 replaced CPython 3.15.3 and Apple Clang 21. Rust 1.100.1 and the source inputs were held fixed. Filesystem caches were uncontrolled. These are fresh processes using installed generic tools, with environment setup excluded. No single cause can be assigned to the timing changes. The panels were originally held back for their Mac trials. This repeat reuses them.

The [scheduled comparison](PLAN.md) covered 6,048 rule timings, 2,592 binding timings and 576 ordinary loop timings per platform. All programs, inputs, answers, schedules and recorded work counts agreed. Each raw file matched its guest digest. The first transfer check used the wrong host working directory. We corrected the directory, then verified the original measurements without replacing any timing.

From this directory run `python3 -IBS -bb audit.py tables` for the archives and their correspondence, or `python3 -IBS -bb audit.py verify` to recompute the reference answers. Add `--library PATH --engine DIRECTORY` to check a compatible StepFast library and a local directory containing the Python extension and its library. The verifier uses the original three readers and compares the two systems position by position. Raw Linux runs are available for [rules](measurements), [the binding](../binding/linux/measurements) and [ordinary loops](../binding/ordinary/linux/measurements).
