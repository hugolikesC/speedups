# A smaller first import for launching ordinary commands

Every command in this 24-job comparison returned a first answer faster on both turns with the direct launcher. This happened under all three tested Python versions on one ARM64 Mac. The effect shrank sharply when the standard launcher was already imported. That distinction matters for callers deciding whether to use it.

[Try the local build](README.md) · [Short account](SUMMARY.md) · [All comparisons](TABLES.md) · [Standard module already present](ready/TABLES.md)

## From a fresh parent

The first clock starts inside a new interpreter, immediately before it imports the launcher. It ends with the exit code and both streams in memory. The call clock excludes the import. The process clock includes starting and collecting the parent interpreter itself. Each cell shows ratios for the two passes. Divide the standard total by the direct total. Above one favors the direct launcher.

| CPython | Import and command | Call alone | Whole parent process | Jobs above 2× twice including import |
| --- | ---: | ---: | ---: | ---: |
| 3.10.22 | 1.599× / 1.643× | 1.128× / 1.164× | 1.215× / 1.231× | 0 of 24 |
| 3.13.18 | 2.022× / 2.015× | 1.123× / 1.155× | 1.269× / 1.261× | 20 of 24 |
| 3.15.3 | 1.937× / 1.950× | 1.168× / 1.166× | 1.257× / 1.254× | 19 of 24 |

The [original plan](PLAN.md) required totals above 1.25 on both turns, at least 18 repeated wins and each of three job families above 1.05 twice. The first-answer clock passed on all three versions. The process clock passed on 3.13 and 3.15. The call alone missed on all three. No individual first answer improved tenfold twice.

For scale, on 3.13 the standard first answer averaged 20.54 and 21.20 ms per job. The direct path averaged 10.15 and 10.52 ms. Importing the standard library launcher alone took about 9.5 ms in these fresh interpreters. The direct extension took about 0.48 ms. Import alone can therefore look nearly twenty times faster. Measuring the answer matters more.

## Give the standard implementation its import for free

The [second test](ready/PLAN.md) uses the same 24 jobs on 3.15.3 and imports `subprocess` in **both** parents before timing. The native extension must still load at the start of the request. The standard path repeats an import that is already satisfied. The process clock includes the initial import on both sides.

| Comparison | Turn 1 | Turn 2 | Repeated wins |
| --- | ---: | ---: | ---: |
| First answer | 1.037× | 1.075× | 18 of 24 |
| First call alone | 1.089× | 1.136× | 23 of 24 |
| Whole parent process | 1.014× | 1.013× | 13 of 24 |

No clock cleared the original bar here. Across the four Python jobs, the first-answer ratios fell to 1.009× and 1.031×. The four FirstStep commands retained 1.066× and 1.093×. A program that already relies on the full standard API has much less to gain.

## What can transfer

The [extension](launch.c) starts an ordinary executable using macOS process creation with additional descriptors closed by default. It sets up null input, drains two pipes and returns the exit status and bytes. It does no analysis of the executable and needs no previous answer. The underlying program is unchanged. This is a narrow interface for trusted, finite commands, with absolute paths and an 8 MiB limit on each stream. There is no timeout, interactive input or general replacement for the standard library.

The [test panel](study.py) contains 16 system utilities, four Python programs and four [FirstStep](../guarded-steps/firststep/patchwork/USAGE.md) commands. It covers copying, sorting, selection, text conversion, numerical work, binary outputs, diagnostics and expected nonzero exits. Each timing uses a new interpreter and child. All methods use the same arguments, working directory, standard input policy and captured streams. The runner compares every status and output byte against a separate reference run. A separate [test suite](check.py) passed 81 checks each under CPython 3.10 through 3.15.

These are small, known examples. OS file caches may be warm. Import costs depend on the Python installation and what is already loaded. A command spending seconds computing can easily erase a millisecond-scale benefit. No inference about other machines or operating systems follows automatically.

## Evidence

The [initial protocol](https://github.com/hugolikesC/speedups/commit/03c71c7ed9d43da2681d4c2f197c1cf35f14039e) preceded the 1,440 [primary observations](measurements). The [follow-up protocol](https://github.com/hugolikesC/speedups/commit/3c120dff2b349f1a6c71801ed1888a64a49488a4) preceded the 480 [additional observations](ready/measurements). Both runs used five paired blocks per command and pass. Each total sums command medians. The second turn reverses both orders and changes the fixtures. These repeated comparisons share one physical Mac and many of the same commands.

Run `python3 -IBS -bb audit.py verify` from this folder to regenerate the tables in memory and compare both record manifests, schedules, inputs, timings, fingerprints and output digests. The [build guide](README.md) explains how to repeat the measurements.
